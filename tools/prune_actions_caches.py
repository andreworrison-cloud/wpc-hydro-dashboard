"""Retire superseded forecast checkpoints in exact main namespaces.

No artifact, branch, publication or scientific archive deletion is supported.
The normal command previews the plan; deletion needs --delete-superseded.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.parse
import urllib.request

RETAIN = {'cam-gdi-dynamics-v1-': 1,
          # Forecast checkpoints are rebuildable from current model sources.
          # One newest copy avoids multi-GB duplicate cache pressure while
          # preserving a warm operational checkpoint.
          'gdi-focused-forecast-': 1,
          # Day 1 repeats can save an unchanged 48-hour native checkpoint.
          # Retain one per cache version, subject to the producer and age
          # guards below; published products and numeric histories are separate.
          'gdi-focused-day1-': 1,
          'rap-gdi-dynamics-': 2,
          'cam-native-v2-cam-': 2,
          'cam-native-v2-ero-': 2}
DAY1_PREFIX = 'gdi-focused-day1-'
DAY1_MINIMUM_AGE = timedelta(hours=1)


def stamp(value):
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if parsed.tzinfo is None:
        raise ValueError('Cache timestamps require an explicit timezone')
    return parsed


def plan(rows, now=None):
    now = now or datetime.now(timezone.utc)
    keep, obsolete = [], []
    for prefix, count in RETAIN.items():
        eligible = [r for r in rows if r.get('ref') == 'refs/heads/main'
                    and re.fullmatch(re.escape(prefix)+r'\d+',r.get('key',''))]
        # An incompatible cache version is not a replacement for an older
        # Day 1 checkpoint, even when the human-readable prefix agrees.
        versions = {r.get('version') for r in eligible} if prefix == DAY1_PREFIX else {None}
        for version in sorted(versions, key=str):
            entries = [r for r in eligible if prefix != DAY1_PREFIX or r.get('version') == version]
            entries.sort(key=lambda r:(stamp(r['created_at']), str(r['id'])), reverse=True)
            keep.extend(entries[:count])
            for row in entries[count:]:
                if prefix == DAY1_PREFIX and now - stamp(row['created_at']) < DAY1_MINIMUM_AGE:
                    keep.append(row)
                else:
                    obsolete.append(row)
    return keep, obsolete


def verified_day1_replacement(repository, row, retained, request):
    """A completed, successful producer must have a still-present newer copy."""
    base = f'https://api.github.com/repos/{repository}'

    def producer(cache, require_success):
        run_id = cache['key'].removeprefix(DAY1_PREFIX)
        run = request(base + '/actions/runs/' + run_id)
        valid = (run.get('status') == 'completed'
                 and run.get('path', '').split('@', 1)[0] == '.github/workflows/publish_gdi_day1.yml'
                 and run.get('head_branch') == 'main'
                 and run.get('repository', {}).get('full_name') == repository)
        if not valid or (require_success and run.get('conclusion') != 'success'):
            return False
        if not require_success:
            return True
        jobs = request(base + '/actions/runs/' + run_id + '/jobs?per_page=100')
        if jobs.get('total_count', 0) > 100:
            return False
        required = {'Build current GDI product or explicit hourly-input status',
                    'Publish completed suite atomically'}
        for job in jobs.get('jobs', []):
            if job.get('status') != 'completed' or job.get('conclusion') != 'success':
                continue
            steps = job.get('steps') or []
            successful = {s.get('name') for s in steps if s.get('conclusion') == 'success'}
            if required <= successful and any(
                    s.get('conclusion') == 'success' and
                    re.fullmatch(r'Run actions/cache/save@v\d+', s.get('name', '')) for s in steps):
                return True
        return False

    if not producer(row, require_success=False):
        return False
    candidates = [r for r in retained if r.get('ref') == 'refs/heads/main'
                  and re.fullmatch(re.escape(DAY1_PREFIX)+r'\d+', r.get('key', ''))
                  and r.get('version') == row.get('version')
                  and stamp(r['created_at']) > stamp(row['created_at'])]
    for replacement in sorted(candidates, key=lambda r:stamp(r['created_at']), reverse=True):
        if not producer(replacement, require_success=True):
            continue
        # The cache listing supports exact-key filtering. Recheck its ID and
        # version after checking the producer, before deleting the older ID.
        query = urllib.parse.urlencode({'key': replacement['key'], 'ref': 'refs/heads/main', 'per_page': 100})
        live = request(base + '/actions/caches?' + query)
        if live.get('total_count', 0) > 100:
            return False
        if any(all(current.get(k) == replacement.get(k)
                   for k in ('id', 'key', 'ref', 'version', 'created_at', 'size_in_bytes'))
               for current in live.get('actions_caches', [])):
            return {'candidate_producer_completed': True,
                    'replacement_cache_id': replacement['id'],
                    'replacement_key': replacement['key'],
                    'replacement_run_id': int(replacement['key'].removeprefix(DAY1_PREFIX)),
                    'replacement_run_status': 'completed',
                    'replacement_run_conclusion': 'success',
                    'replacement_build_publish_and_save_succeeded': True,
                    'replacement_identity_rechecked': True,
                    'cache_version': replacement.get('version')}
    return False


def maintain(repository, token, delete=False, *, request=None, now=None, report_path=None):
    if not re.fullmatch(r'[\w.-]+/[\w.-]+',repository):
        raise ValueError('Invalid repository identity')
    base=f'https://api.github.com/repos/{repository}/actions/caches'
    def network_request(url,method='GET'):
        req=urllib.request.Request(url,method=method,headers={'Accept':'application/vnd.github+json','Authorization':'Bearer '+token,'User-Agent':'WPC-Derived-Cache-Maintenance/1','X-GitHub-Api-Version':'2022-11-28'})
        try:
            with urllib.request.urlopen(req,timeout=30) as response:
                return json.load(response) if method=='GET' else True
        except urllib.error.HTTPError as exc:
            if method=='DELETE' and exc.code==404:return False  # already evicted
            raise
    request = request or network_request
    rows=[]
    for page in range(1,11):
        payload=request(base+f'?per_page=100&page={page}')
        rows.extend(payload['actions_caches'])
        if page*100 >= payload['total_count']:break
    else:raise ValueError('Cache inventory exceeds bounded maintenance request')
    keep,obsolete=plan(rows, now=now)
    result={'retained':[{'id':r['id'],'key':r['key'],'bytes':r['size_in_bytes']} for r in keep],
            'superseded':[{'id':r['id'],'key':r['key'],'bytes':r['size_in_bytes']} for r in obsolete],
            'deleted':delete,'bytes_released':0,'deleted_count':0,'deleted_caches':[],
            'protected':[], 'already_absent':[],
            'day1_policy':'One checkpoint per cache version; older copies need a one-hour age and a newer completed successful build, publication and cache save.'}
    try:
        if delete:
            for row in obsolete:
                if not isinstance(row['id'],int) or row['id'] <= 0:raise ValueError('Invalid cache identifier')
                proof = None
                if row['key'].startswith(DAY1_PREFIX):
                    proof = verified_day1_replacement(repository, row, keep, request)
                    if not proof:
                        result['protected'].append({'id':row['id'],'key':row['key'],
                            'reason':'No still-present newer cache from a completed successful Day 1 producer'})
                        continue
                if request(base+'/'+str(row['id']),'DELETE'):
                    result['bytes_released'] += row['size_in_bytes']
                    result['deleted_count'] += 1
                    result['deleted_caches'].append({'id':row['id'],'key':row['key'],'bytes':row['size_in_bytes'],
                                                    **({'replacement_verification':proof} if proof else {})})
                else:
                    result['already_absent'].append(row['id'])
    finally:
        if report_path:
            report_path=Path(report_path)
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2),flush=True)
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--delete-superseded',action='store_true')
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    maintain(os.environ['GITHUB_REPOSITORY'],os.environ['GITHUB_TOKEN'],args.delete_superseded,report_path=args.report)

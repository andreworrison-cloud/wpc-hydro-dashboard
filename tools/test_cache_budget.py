"""Protect current products and cache namespaces during storage maintenance."""
import hashlib
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import tempfile
import unittest
from urllib.parse import parse_qs, urlparse
from prune_gdi_dynamics_cache import prune
from prune_actions_caches import plan, maintain

NOW = datetime(2026, 12, 9, 20, tzinfo=timezone.utc)


def checkpoint(number, *, hours=3, version='native-v1'):
    return {'id':number, 'key':f'gdi-focused-day1-{1000+number}',
            'ref':'refs/heads/main', 'version':version, 'size_in_bytes':1_800_000_000,
            'created_at':(NOW-timedelta(hours=hours)).isoformat()}


class CacheAPI:
    def __init__(self, rows, problem=None):
        self.rows=rows; self.problem=problem; self.deleted=[]

    def request(self, url, method='GET'):
        path=urlparse(url).path; query=parse_qs(urlparse(url).query)
        if method=='DELETE':
            self.deleted.append(int(path.rsplit('/',1)[1]))
            return self.problem != 'already-absent'
        if '/actions/caches' in path:
            rows=self.rows
            if 'key' in query:
                rows=[r for r in rows if r['key']==query['key'][0]]
                if self.problem=='missing-replacement':rows=[]
            return {'total_count':len(rows),'actions_caches':rows}
        if path.endswith('/jobs'):
            if self.problem=='api-error':raise RuntimeError('HTTP 503; no proof available')
            names=['Build current GDI product or explicit hourly-input status',
                   'Publish completed suite atomically','Run actions/cache/save@v6']
            steps=[{'name':n,'conclusion':'success'} for n in names]
            if self.problem=='failed-build':steps[0]['conclusion']='failure'
            return {'total_count':1,'jobs':[{'status':'completed','conclusion':'success','steps':steps}]}
        if '/actions/runs/' in path:
            run={'status':'completed','conclusion':'success','head_branch':'main',
                 'path':'.github/workflows/publish_gdi_day1.yml',
                 'repository':{'full_name':'andreworrison-cloud/wpc-hydro-dashboard'}}
            if path.endswith('/1002'):
                if self.problem=='active-replacement':run['status']='in_progress'
                if self.problem=='failed-replacement':run['conclusion']='failure'
                if self.problem=='wrong-producer':run['path']='.github/workflows/unrelated.yml'
            if path.endswith('/1001') and self.problem=='active-candidate':run['status']='in_progress'
            return run
        raise AssertionError(url)


class CacheTests(unittest.TestCase):
    def fixture(self,root):
        cache=root/'cam-dynamics/native';runs=[]
        for model in ('hrrr','rrfs'):
            samples=[]
            for lead in range(7):
                path=cache/model/'2026110418'/f'F{lead:03d}.npz';path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(b'complete-derived-checkpoint')
                row={'cycle':'2026-11-04T18:00:00+00:00','lead':lead,'grid_md5':'grid'}
                path.with_suffix('.json').write_text(json.dumps(dict(row,model=model,recipe='cam_gdi_dynamics_v1',sha256=hashlib.sha256(path.read_bytes()).hexdigest())))
                samples.append(row)
            runs.append({'model':model,'samples':samples})
        base=root/'base.json';base.write_text(json.dumps({'source_metadata':runs}))
        old=cache/'hrrr/2026110412/F000.npz';old.parent.mkdir();old.write_bytes(b'old-rebuildable-cache')
        return cache,base,old

    def test_only_current_frames_are_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache,base,old=self.fixture(Path(tmp));r=prune(base,cache)
            self.assertFalse(old.exists());self.assertTrue(r['save_cache']);self.assertEqual(r['retained_frames'],14)
            self.assertEqual(len(list(cache.rglob('*.npz'))),14)

    def test_bad_selection_does_not_remove_old_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache,base,old=self.fixture(Path(tmp));(cache/'hrrr/2026110418/F002.npz').write_bytes(b'corrupt')
            with self.assertRaises(ValueError):prune(base,cache)
            self.assertTrue(old.exists())

    def test_oversized_checkpoint_is_not_uploaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache,base,old=self.fixture(Path(tmp));self.assertFalse(prune(base,cache,budget=1)['save_cache'])

    def test_unrelated_cache_and_pr_namespace_are_never_deleted(self):
        rows=[{'id':i,'key':key,'ref':ref,'created_at':f'2026-11-04T{hour:02d}:00:00Z'} for i,key,ref,hour in (
            (1,'cam-gdi-dynamics-v1-111','refs/heads/main',18),
            (2,'cam-gdi-dynamics-v1-222','refs/heads/main',19),
            (3,'cam-gdi-dynamics-v1-333','refs/pull/35/merge',17),
            (4,'unrecognized-rap-cache-111','refs/heads/main',17),
            (5,'setup-python-pip','refs/heads/main',17))]
        keep,delete=plan(rows);self.assertEqual([r['id'] for r in keep],[2]);self.assertEqual([r['id'] for r in delete],[1])

    def test_single_or_empty_cache_never_removes_newest(self):
        self.assertEqual(plan([]),([],[]))
        one={'id':1,'key':'cam-gdi-dynamics-v1-1','ref':'refs/heads/main','created_at':'2026-11-04T18:00:00Z'}
        self.assertEqual(plan([one]),([one],[]))

    def test_forecast_and_day1_keep_one_checkpoint_after_the_age_guard(self):
        rows=[]
        for prefix in ('gdi-focused-forecast-','gdi-focused-day1-'):
            for i in range(1,5):
                rows.append({'id':prefix+str(i),'key':prefix+str(i),'ref':'refs/heads/main',
                             'created_at':f'2026-11-04T{i:02d}:00:00Z'})
        keep,obsolete=plan(rows)
        self.assertEqual(
            {r['key'] for r in keep},
            {'gdi-focused-forecast-4','gdi-focused-day1-4'}
        )
        self.assertEqual(len(obsolete),6)

    def test_day1_keeps_recent_future_and_incompatible_version_checkpoints(self):
        rows=[checkpoint(1,hours=4),checkpoint(2,hours=0.5),checkpoint(3,hours=-1),
              checkpoint(4,hours=5,version='old-compatible-runtime')]
        keep,obsolete=plan(rows,now=NOW)
        self.assertEqual({r['id'] for r in keep},{2,3,4})
        self.assertEqual({r['id'] for r in obsolete},{1})

    def test_day1_retirement_requires_verified_completed_replacement(self):
        api=CacheAPI([checkpoint(1,hours=3),checkpoint(2,hours=2)])
        with tempfile.TemporaryDirectory() as tmp,redirect_stdout(io.StringIO()):
            report=Path(tmp)/'cache-cleanup.json'
            result=maintain('andreworrison-cloud/wpc-hydro-dashboard','',True,
                           request=api.request,now=NOW,report_path=report)
            saved=json.loads(report.read_text())
        self.assertEqual(api.deleted,[1]);self.assertEqual(result['bytes_released'],1_800_000_000)
        self.assertEqual(saved['deleted_count'],1)
        proof=saved['deleted_caches'][0]['replacement_verification']
        self.assertEqual(proof['replacement_run_id'],1002)
        self.assertTrue(proof['replacement_build_publish_and_save_succeeded'])
        self.assertTrue(proof['replacement_identity_rechecked'])

    def test_active_failed_missing_or_unrecognized_replacements_are_protected(self):
        for problem in ('active-candidate','active-replacement','failed-replacement',
                        'failed-build','missing-replacement','wrong-producer'):
            with self.subTest(problem=problem):
                api=CacheAPI([checkpoint(1,hours=3),checkpoint(2,hours=2)],problem)
                with redirect_stdout(io.StringIO()):
                    result=maintain('andreworrison-cloud/wpc-hydro-dashboard','',True,
                                   request=api.request,now=NOW)
                self.assertFalse(api.deleted);self.assertEqual(result['bytes_released'],0)
                self.assertEqual(len(result['protected']),1)

    def test_api_error_is_not_permission_to_retire_a_checkpoint(self):
        api=CacheAPI([checkpoint(1,hours=3),checkpoint(2,hours=2)],'api-error')
        with redirect_stdout(io.StringIO()),self.assertRaises(RuntimeError):
            maintain('andreworrison-cloud/wpc-hydro-dashboard','',True,request=api.request,now=NOW)
        self.assertFalse(api.deleted)

    def test_already_evicted_cache_is_not_counted_as_newly_released_storage(self):
        api=CacheAPI([checkpoint(1,hours=3),checkpoint(2,hours=2)],'already-absent')
        with redirect_stdout(io.StringIO()):
            result=maintain('andreworrison-cloud/wpc-hydro-dashboard','',True,request=api.request,now=NOW)
        self.assertEqual(result['already_absent'],[1])
        self.assertEqual(result['deleted_count'],0);self.assertEqual(result['bytes_released'],0)

    def test_lookalike_namespace_and_open_pr_caches_are_protected(self):
        rows=[{'id':i,'key':key,'ref':ref,'created_at':'2026-11-04T00:00:00Z'} for i,key,ref in (
            (1,'gdi-focused-forecast-private-1','refs/heads/main'),
            (2,'gdi-focused-day1-123','refs/pull/39/merge'),
            (3,'unrecognized-native-cache-2026110400','refs/heads/main'))]
        self.assertEqual(plan(rows),([],[]))

    def test_rap_and_native_cam_current_and_previous_copies_are_kept(self):
        rows=[]
        for prefix in ('rap-gdi-dynamics-','cam-native-v2-cam-','cam-native-v2-ero-'):
            for i in range(1,5):
                rows.append({'id':prefix+str(i),'key':prefix+str(i),'ref':'refs/heads/main',
                             'created_at':f'2026-11-04T{i:02d}:00:00Z'})
        keep,obsolete=plan(rows)
        self.assertEqual(len(keep),6);self.assertEqual(len(obsolete),6)
        self.assertTrue(all(r['key'].endswith(('3','4')) for r in keep))


if __name__=='__main__':unittest.main(verbosity=2)

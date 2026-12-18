"""Exploratory outcome-only pairing. Never derive predictor times or values from later data."""
import json
import math
from datetime import timedelta
from statistics import median
from audit import (DOMAINS, HERE, STEP, after_event, matched, read_shift, require,
                   stamp, time, write)


def sample_outcome(samples, slot, decision):
    # The preceding grid tick is an outcome reference, never assumed to have arrived.
    times = [slot + k*STEP for k in range(13)]
    if not (slot <= decision < slot+STEP):
        return {'status':'late_decision'}
    if not all(t in samples and math.isfinite(samples[t]['value']) for t in times):
        return {'status':'missing_sample'}
    future = [t for t in times if decision < t <= decision+timedelta(hours=1)]
    require(len(future)==12, 'wrong horizon')
    peak_at = max(future, key=lambda t:samples[t]['value'])
    change = samples[peak_at]['value']-samples[slot]['value']
    flags = sorted({str(samples[t]['approval']) for t in times})
    return dict(status='complete',approval='/'.join(flags),base_cfs=samples[slot]['value'],
                peak_utc=stamp(peak_at),peak_cfs=samples[peak_at]['value'],
                signed_peak_delta_cfs=round(change,6),positive_rise_cfs=round(max(0,change),6))


def main():
    manifest = json.loads(DOMAINS.read_text())
    ticks,clocks,_ = read_shift()
    desk = matched(ticks,clocks)
    verification = after_event(manifest)
    out = []
    for slot,c in desk.items():
        if slot.minute!=0:
            continue
        at = time(c['at_utc'])
        require(time(c['latest_valid_utc'])<=at and time(c['latest_ready_utc'])<=at
                and all(time(f['ready_utc'])<=at for f in c['frames'].values()),'future rain')
        for metro, info in manifest.items():
            view = c['metros'][metro.replace('-','_')]
            for site, station in sorted(info['sites'].items()):
                rain = view['basins'][site]
                row = dict(domain=metro,site=site,decision_utc=stamp(at),rain_end=c['latest_valid_utc'],
                           basin_15min_in=rain['latest']['in'],basin_1h_in=rain['h1']['in'],
                           basin_3h_in=rain['h3']['in'],reference_utc=stamp(slot),
                           reference_source='verification_only',area_mi2=station['area_mi2'])
                resp = sample_outcome(verification[metro,site],slot,at)
                if any(row[k] is None for k in ('basin_15min_in','basin_1h_in','basin_3h_in')):
                    resp = {'status':'missing_rain'}
                if resp['status']=='complete':
                    resp['rise_cfs_mi2'] = round(resp['positive_rise_cfs']/station['area_mi2'],6)
                row.update(resp)
                out.append(row)
    keys = dict.fromkeys(k for r in out for k in r)
    write(HERE/'outcomes.csv', [dict(keys, **r) for r in out])
    for m in manifest:
        for slot in sorted({r['reference_utc'] for r in out}):
            rr=[r for r in out if r['domain']==m and r['reference_utc']==slot and r['status']=='complete']
            print(m,slot[11:16],len(rr),sum(r['positive_rise_cfs']>0 for r in rr),
                  [round(median(r[k] for r in rr),4) for k in ('basin_15min_in','basin_1h_in',
                                                               'basin_3h_in','positive_rise_cfs',
                                                               'rise_cfs_mi2')] if rr else 'missing')


if __name__ == '__main__':
    main()

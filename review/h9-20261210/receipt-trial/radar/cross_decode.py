"""Independent ecCodes decoder at pre-fixed corners, center and wettest retained cell of each metro."""
import argparse, gzip, hashlib, json
from pathlib import Path
from urllib.request import Request,urlopen
import eccodes as ec
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--state',type=Path,required=True);p.add_argument('--output',type=Path);a=p.parse_args()
out=a.state/'radar';events=[json.loads(s) for s in (out/'events.jsonl').read_text().splitlines()];ev=sorted(events,key=lambda s:s['valid_utc'])
# Near-start, latest, and most spatially variable check (St. Louis rain amount); de-duplicate sources.
sample={r['payload_sha256']:r for r in [ev[0],ev[-1],max(ev,key=lambda r:r['coverage']['st_louis']['max_mm'] or 0)]}
checks=[]
for r in sample.values():
    with urlopen(Request(r['source'],headers={'User-Agent':'WPC-H9-independent-archive-check/1'}),timeout=20) as f:b=f.read()
    assert hashlib.sha256(b).hexdigest()==r['payload_sha256'];g=ec.codes_new_from_message(gzip.decompress(b))
    try:
        ni,nj,scan,cat,num,disc=[ec.codes_get(g,k) for k in ['Ni','Nj','scanningMode','parameterCategory','parameterNumber','discipline']]
        assert (ni,nj,scan,cat,num,disc)==(7000,3500,0,6,45,209)
        lon=(ec.codes_get(g,'longitudeOfFirstGridPointInDegrees')+180)%360-180;lat=ec.codes_get(g,'latitudeOfFirstGridPointInDegrees');dx=ec.codes_get(g,'iDirectionIncrementInDegrees');dy=ec.codes_get(g,'jDirectionIncrementInDegrees')
        with np.load(out/r['crop_file']) as z:
            for name,w,n in [('charlotte',-81.15,35.55),('st_louis',-90.59,38.9)]:
                v=z[name];nr,nc=v.shape
                pts=[(0,0),(nr-1,0),(0,nc-1),(nr-1,nc-1),(nr//2,nc//2),np.unravel_index(np.nanargmax(v),v.shape)];ii=[round((lat-(n-.01*(iy+.5)))/dy)*ni+round((w+.01*(ix+.5)-lon)/dx) for iy,ix in pts]
                raw=np.asarray(ec.codes_get_double_elements(g,'values',ii));raw[raw<0]=np.nan;cropped=np.array([v[q] for q in pts]);assert np.allclose(cropped,raw,equal_nan=True,rtol=0,atol=.001)
                checks.append({'valid_utc':r['valid_utc'],'source_sha256':r['payload_sha256'],'metro':name,'n':len(pts),'max_difference_mm':float(np.nanmax(np.abs(cropped-raw)))})
    finally:ec.codes_release(g)
result={'setting':'independent reread solely for decoding QA; never substitute these times in receipts','eccodes_version':ec.codes_get_api_version(),'checks':checks,'point_count':sum(c['n'] for c in checks)}
if a.output:a.output.write_text(json.dumps(result,indent=1)+'\n')
print(json.dumps(result))

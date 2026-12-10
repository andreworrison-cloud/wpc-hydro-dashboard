"""Build the standalone local-file viewer. Python 3, NumPy and Pillow; reads only bundled inputs."""
import datetime as dt, io,base64,json,csv
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parents[1]; D=P/'desk'
def j(p):return json.loads((P/p).read_text())
def csvs(p):
 with (P/p).open() as f:return list(csv.DictReader(f))
def ix(p):return {r['site']:r for r in csvs(p)}
def iso(t):return dt.datetime.fromisoformat(str(t).replace('Z','+00:00')).timestamp()
BOUNDS=[-90.67,38.42,-89.97,38.88];W,S,E,N=BOUNDS
STEPS=['06:00','06:30','07:00','07:30','08:00','08:35','08:36','09:00','10:00','11:00','12:00','12:40','14:00','15:59']; BASE=iso('2022-07-26T00:00:00Z')
RAIN=['#f0f3ef','#ccdfd4','#8ac9b4','#46a99b','#166674','#364774','#713862'];SURP=['#547896','#88a4b7','#b6c9d2','#dae3e5','#f8dd8c','#e8a957','#ac5649'];AGE=['#075d67','#4b9e93','#a7caaa','#eef2e9']; IC=['#ebf0e9','#c4d9c9','#9abcb0','#639c90','#347a72','#145959'];NODATA='#bcc2bf'
def png(a,bins,pal):
 valid=np.isfinite(a);v=np.zeros(a.shape,np.uint8);v[valid]=1+np.digitize(a[valid],bins);im=Image.fromarray(v).convert('P');rgb=[tuple(bytes.fromhex(c[1:])) for c in [NODATA]+pal];im.putpalette([w for color in rgb for w in color]);buf=io.BytesIO();im.save(buf,format='PNG',optimize=True);return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
def crop(a):
 lon,lat=a['lon'],a['lat'];x=(lon>=W)&(lon<E);y=(lat>=S)&(lat<N);assert np.allclose([min(lon[x])-.005,min(lat[y])-.005,max(lon[x])+.005,max(lat[y])+.005],BOUNDS,atol=1e-5);return x,y
def geojson(g):
 # Simplify numerical precision only, to ~1 m at this latitude. Display geometry not used for statistics.
 if isinstance(g,(float,int)):return round(g,5)
 return [geojson(x) for x in g]
def geo(g):return [geojson(x) for x in (g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']])]
def main():
 m=j('comparison/match.json');elig=m['eligible_sites'];pairs=[p for p in csvs('comparison/pairs.csv') if int(p['strict'])];ground=ix('ground/basin_context.csv');gg=ix('gauges/response.csv');ex=ix('rain/basin-exposure.csv');rawf=csvs('forecast/basin_forecast.csv');bm={f['properties']['site']:geo(f['geometry']) for f in j('gauges/basins.geojson')['features']};qs=csvs('gauges/discharge.csv');rser=csvs('rain/basin-rain-series.csv');bas={}
 for site in elig:
  r=gg[site];data=ground[site]; f=next(x for x in rawf if x['site']==site and x['window_utc']=='03_09'); q=[[round((iso(z['valid_utc'])-BASE)/60,1),round((float(z['q_cfs'])-float(r['baseline_q_cfs']))/float(r['area_mi2']),3)] for z in qs if z['site']==site and iso(z['valid_utc'])>=BASE];rs=[[z['valid_utc'][11:19],z['archive_utc'][11:19],round(float(z['upstream_mean_mm'])/25.4,3)] for z in rser if z['site']==site];
  bas[site]=dict(name=r['name'].replace(', MO',''),xy=[float(r['lon']),float(r['lat'])],geo=bm[site],area=float(r['area_mi2']),inc=float(r['peak_increment_cfs_mi2']),peak=r['peak_time_utc'],est=r['peak_qualifier'],imperv=float(data['imperv_pct']),sat=float(data['nwm_sat_pct']),satValid=float(data['nwm_valid_pct']),prior=float(data['antecedent_5d_in']),total=float(ex[site]['pass2_00_18_in']),burst=float(ex[site]['peak_basin_mean_15min_in']),ffg=float(f['ffg_in']),forecast=float(f['surplus_eligible_area_in']) if f['surplus_eligible_area_in'] else None,fcoverage=float(f['eligible_area_pct']),q=q,rain=rs)
 rain=np.load(P/'rain/native-crops.npz');x,y=crop(rain);key='RadarOnly_QPE_15M';arr=rain[key][:,y][:,:,x].astype(float)/25.4;times=np.array(list(map(iso,rain[key+'_valid'])));posts=np.array(list(map(iso,rain[key+'_archive'])));assert np.all(np.diff(times)==900) and np.all(np.diff(posts)>0);frames=[]
 for t in STEPS:
  now=iso('2022-07-26T'+t+':00Z');elig_idx=np.flatnonzero((times<=now)&(posts<=now));i=elig_idx[-1];cur=arr[i];assert now-times[i]<=30*60
  prior=np.maximum.reduce(np.where(arr[elig_idx]>=.25,times[elig_idx,None,None],-1));ages=np.where(prior>=0,(now-prior)/60,9999.);ages[~np.isfinite(cur)]=np.nan
  # Inclusive upper thresholds: 15 min, 30 min, 60 min; old and not yet hit share a category.
  frames.append(dict(clock=t,post=str(rain[key+'_archive'][i])[11:19],valid=str(rain[key+'_valid'][i])[11:19],amount=png(cur,[.01,.10,.25,.50,.75,1],RAIN),age=png(ages,[15.001,30.001,60.001],AGE)))
 ff=np.load(P/'forecast/grid.npz');x,y=crop(ff);forecast={w:png(ff['surplus_'+w][y][:,x],[-4,-3,-2,0,.5,1],SURP) for w in ['03_09','09_12']};warnings=[dict(n=f['properties']['event'],start=f['properties']['begin_utc'],end=f['properties']['end_utc'],em=f['properties']['emergency'],geo=geo(f['geometry'])) for f in j('impact/warning_polygons.geojson')['features']];reports=[dict(v=r['impact_valid_utc'],p=r['bulletin_issue_utc'],xy=[float(r['lon']),float(r['lat'])]) for r in csvs('impact/reports.csv') if W<=float(r['lon'])<=E and S<=float(r['lat'])<=N];data=dict(bounds=BOUNDS,bas=bas,frames=frames,forecast=forecast,pairs=pairs,featured=m['featured'],report=reports,warn=warnings,ic=IC,sc=SURP,rc=RAIN,ac=AGE,nodata=NODATA)
 html=(D/'template.html').read_text().replace('__DATA__',json.dumps(data,separators=(',',':'),allow_nan=False).replace('</','<\\/'));(P/'st-louis-desk.html').write_text(html)
if __name__=='__main__':main()

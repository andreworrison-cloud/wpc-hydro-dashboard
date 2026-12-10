"""Area-weighted summaries of the sampled forecast/verification grid, GDAL/OGR and NumPy."""
import csv,json
from pathlib import Path
from osgeo import ogr,osr
import numpy as np
O=Path(__file__).resolve().parent
def main():
    grid=np.load(O/'grid.npz')
    lon=grid['lon'];lat=grid['lat'];dx=np.median(np.diff(lon))/2;dy=-np.median(np.diff(lat))/2
    ll=osr.SpatialReference();ll.ImportFromEPSG(4326);ll.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    al=osr.SpatialReference();al.ImportFromEPSG(5070);al.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    tx=osr.CoordinateTransformation(ll,al)
    feats=json.loads((O.parent/'gauges'/'basins.geojson').read_text())['features'];rows=[]
    def cell(x,y):
        ring=ogr.Geometry(ogr.wkbLinearRing)
        for a,b in [(x-dx,y+dy),(x+dx,y+dy),(x+dx,y-dy),(x-dx,y-dy),(x-dx,y+dy)]:ring.AddPoint_2D(a,b)
        g=ogr.Geometry(ogr.wkbPolygon);g.AddGeometry(ring);g.Transform(tx);return g
    for f in feats:
        p=f['properties'];g=ogr.CreateGeometryFromJson(json.dumps(f['geometry']))
        w,e,s,n=g.GetEnvelope();g.Transform(tx);g=g.MakeValid();A=g.Area();weights=np.zeros((len(lat),len(lon)))
        for i in np.where((lat+dy>=s)&(lat-dy<=n))[0]:
            for j in np.where((lon+dx>=w)&(lon-dx<=e))[0]:
                a=cell(lon[j],lat[i]);weights[i,j]=g.Intersection(a).Area()/A
        assert abs(weights.sum()-1)<0.0001,(p['site'],weights.sum())
        for k in ('03_09','09_12'):
            def mean(v):
                good=np.isfinite(v);den=weights[good].sum()
                return round(float(np.sum(v[good]*weights[good])/den),5) if den else ''
            def pct(mask):return round(float(100*np.sum(weights[mask])),4)
            s=grid['surplus_'+k];q=grid['qpf_'+k];ff=grid['ffg_'+k];obs=grid['qpe_verify_'+k]
            eligible=np.isfinite(s);mobs=np.isfinite(obs)&np.isfinite(ff);valid=pct(eligible)
            rows.append(dict(site=p['site'],name=p['name'],window_utc=k,qpf_in=mean(q),ffg_in=mean(ff),surplus_eligible_area_in=mean(s),eligible_area_pct=valid,positive_area_pct_of_eligible=round(100*pct(s>0)/valid,3) if valid else '',verify_qpe_in=mean(obs),verify_qpe_and_ffg_area_pct=pct(mobs),verify_qpe_exceeding_ffg_pct_of_valid=round(100*pct(mobs&(obs>ff))/pct(mobs),3) if pct(mobs)>0 else ''))
    with (O/'basin_forecast.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
if __name__=='__main__':main()

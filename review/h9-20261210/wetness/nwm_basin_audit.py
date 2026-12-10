"""Matched-time H9 research diagnostic. Requires GDAL Python bindings and numpy.
Usage: python nwm_basin_audit.py --basins PATH [--nc nwm.nc] [--out result.json]
The basin directory contains four USGS WBD GeoJSONs (see geometry_sha256 below).
"""
from argparse import ArgumentParser
from datetime import datetime, timezone
import hashlib, json, math, urllib.request
from pathlib import Path
import numpy as np
from osgeo import gdal, ogr, osr
gdal.UseExceptions()
ogr.UseExceptions()
URL = ('https://noaa-nwm-pds.s3.amazonaws.com/nwm.20261210/analysis_assim/'
       'nwm.t00z.analysis_assim.land.tm00.conus.nc')
NAMES = {'california':'18070105','sierra':'16050102','midsouth':'03180002','florida':'03100204'}
def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()

def basin_summary(path, huc, ds, band):
    geo = json.loads(path.read_text())['features']
    assert len(geo) == 1 and geo[0]['properties']['huc8'] == huc
    name = geo[0]['properties']['name']
    poly = ogr.CreateGeometryFromJson(json.dumps(geo[0]['geometry']))
    source = osr.SpatialReference(); source.ImportFromEPSG(4326)
    source.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    crs = ds.GetSpatialRef(); crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    poly.Transform(osr.CoordinateTransformation(source, crs))
    xmin,xmax,ymin,ymax = poly.GetEnvelope()
    x0,dx,_,y0,_,dy = ds.GetGeoTransform()
    assert dx == 1000 and dy == -1000
    c0,c1 = math.floor((xmin-x0)/dx),math.ceil((xmax-x0)/dx)
    r0,r1 = math.floor((ymax-y0)/dy),math.ceil((ymin-y0)/dy)
    assert 0 <= c0 < c1 <= ds.RasterXSize and 0 <= r0 < r1 <= ds.RasterYSize
    w,h = c1-c0,r1-r0
    mem = ogr.GetDriverByName('Memory').CreateDataSource('')
    layer = mem.CreateLayer('basin',srs=crs,geom_type=poly.GetGeometryType())
    f = ogr.Feature(layer.GetLayerDefn()); f.SetGeometry(poly); layer.CreateFeature(f)
    n = 8
    mask = gdal.GetDriverByName('MEM').Create('',w*n,h*n,1,gdal.GDT_Byte)
    mask.SetProjection(crs.ExportToWkt())
    mask.SetGeoTransform((x0+c0*dx,dx/n,0,y0+r0*dy,0,dy/n))
    assert gdal.RasterizeLayer(mask,[1],layer,burn_values=[1]) == 0
    weights = mask.ReadAsArray().reshape(h,n,w,n).mean(axis=(1,3))
    raw = band.ReadAsArray(c0,r0,w,h)
    ok = (weights>0) & (raw!=band.GetNoDataValue())
    assert ok.any() and np.all((raw[ok]>=0)&(raw[ok]<=1000))
    v=np.clip(raw[ok]*band.GetScale(),0,1)*100; wt=weights[ok]
    ix=np.argsort(v); ordered=v[ix]; cw=np.cumsum(wt[ix])
    return {'huc8':huc,'name':name,'geometry_sha256':digest(path),
            'valid_grid_area_pct':round(100*wt.sum()/weights.sum(),2),
            'grid_weighted_mean_saturation_pct':round(float(np.average(v,weights=wt)),2),
            'spatial_percentiles_pct':{str(p):round(float(ordered[np.searchsorted(cw,p/100*cw[-1])]),2) for p in (10,50,90)}}
def main():
    p=ArgumentParser();p.add_argument('--basins',type=Path,required=True)
    p.add_argument('--nc',type=Path,default=Path('nwm.nc'))
    p.add_argument('--out',type=Path,default=Path('matched_nwm.json'));a=p.parse_args()
    if not a.nc.exists(): urllib.request.urlretrieve(URL,a.nc)
    d=gdal.Open(f'NETCDF:"{a.nc}":SOILSAT_TOP');b=d.GetRasterBand(1);m=d.GetMetadata()
    assert d.RasterCount==1 and b.GetUnitType()=='1' and abs(b.GetScale()-.001)<1e-9 and b.GetOffset()==0
    assert m['time#units']=='minutes since 1970-01-01 00:00:00 UTC'
    t=datetime.fromtimestamp(int(b.GetMetadataItem('NETCDF_DIM_time'))*60,timezone.utc)
    assert t.strftime('%Y-%m-%d_%H:%M:%S')==m['NC_GLOBAL#model_output_valid_time']=='2026-12-10_00:00:00'
    j={'source':URL,'source_sha256':digest(a.nc),'source_bytes':a.nc.stat().st_size,
       'variable':'SOILSAT_TOP','valid_utc':t.isoformat(),'initialization_utc':m['NC_GLOBAL#model_initialization_time'],
       'method':'Approximate projected-grid area weighting: 8 x 8 subcells on native 1-km Lambert grid; missing cells excluded. Spatial percentiles describe the basin footprint, not climatology.',
       'interpretation':'Fractional saturation of top two NWM layers (~0–40 cm), expressed in percent. Not SPoRT RSM, an event probability, or calibrated susceptibility.',
       'basins':[basin_summary(a.basins/(k+'.geojson'),v,d,b) for k,v in NAMES.items()]}
    a.out.write_text(json.dumps(j,indent=2)+'\n')
if __name__=='__main__':main()

"""Manually rebuild the display-only NWS RFC outlines. No scheduler required."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
from urllib.request import urlopen

SOURCE = ('https://mapservices.weather.noaa.gov/static/rest/services/nws_reference_maps/'
          'nws_reference_map/FeatureServer/11/query?where=1%3D1&outFields=site_id,rfc_name,basin_id,idp_filedate'
          '&outSR=4326&returnGeometry=true&maxAllowableOffset=0.006&geometryPrecision=4&f=geojson')
CENTERS = set('ABRFC APRFC CBRFC CNRFC LMRFC MARFC MBRFC NCRFC NERFC NWRFC OHRFC SERFC WGRFC'.split())


def build(source):
    if source.get('type') != 'FeatureCollection' or source.get('exceededTransferLimit'):
        raise ValueError('Incomplete RFC response')
    lines = defaultdict(list)
    names = {}
    for f in source['features']:
        p, g = f['properties'], f['geometry']
        center = p['basin_id']
        if names.setdefault(center, p['rfc_name']) != p['rfc_name']:
            raise ValueError(f'Conflicting names for {center}')
        if g['type'] not in ('Polygon', 'MultiPolygon'):
            raise ValueError('Unexpected geometry')
        polygons = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        for polygon in polygons:
            for ring in polygon:
                if not ring or ring[0] != ring[-1] or any(len(pt) != 2 or not all(map(math.isfinite, pt)) or not -180 <= pt[0] <= 180 or not -90 <= pt[1] <= 90 for pt in ring):
                    raise ValueError(f'Invalid ring in {center}')
                if any(abs(a[0]-b[0]) > 180 for a, b in zip(ring, ring[1:])):
                    raise ValueError(f'Unsplit antimeridian in {center}')
                # Polygon fragments that collapse to a point/line during NWS
                # generalization cannot depict a meaningful area boundary.
                if len(set(map(tuple, ring))) >= 3:
                    lines[center].append(ring)
    if set(lines) != CENTERS:
        raise ValueError(f'Check NWS center identity change: {sorted(set(lines) ^ CENTERS)}')
    return {'type': 'FeatureCollection', 'features': [
        {'type': 'Feature', 'properties': {'rfc': k, 'name': names[k]},
         'geometry': {'type': 'MultiLineString', 'coordinates': lines[k]}} for k in sorted(CENTERS)]}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, help='An archived response from the NWS query')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.input:
        source = json.loads(args.input.read_bytes())
    else:
        with urlopen(SOURCE, timeout=60) as response:
            source = json.load(response)
    data = build(source)
    args.output.write_text(json.dumps(data, separators=(',', ':')) + '\n', encoding='utf-8')
    print(f'{len(source["features"])} source records -> {len(data["features"])} distinct RFCs; source file dates in milliseconds UTC: {sorted({f["properties"]["idp_filedate"] for f in source["features"]})}')

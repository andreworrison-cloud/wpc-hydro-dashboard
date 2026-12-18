"""Verify frozen inventories without repeating failed network requests."""
import csv,json,hashlib
from collections import Counter
from small_inventory import P,R,read,candidates,geom,sha
def main():
 for p in R.glob('*.source'):
  q=p.with_suffix('');a=read(p);assert sha(q)==a['sha256'],q
 c=read(P/'small-candidates.json');assert candidates()==c
 ledger=read(P/'small-inventory.json');chosen=read(P/'small-geometry.json')
 assert len(c)==len(ledger)==35 and len(chosen)==16
 assert {x['site'] for x in chosen}=={x['site'] for x in ledger if x['status']=='selected'}
 seen=[]
 for x in chosen:
  g=geom(x['geometry']);assert .8<=g.Area()/2589988.110336/x['area']<=1.2
  assert all(not g.Intersects(h) or g.Intersection(h).Area()/min(g.Area(),h.Area())<=.01 for h in seen)
  seen.append(g)
 w=read(P/'wbd-geometries.json');assert len(w)==540 and len({(x['city'],x['huc'])for x in w})==540
 assert all(geom(x['geometry']).IsValid()for x in w)
 ctx=list(csv.DictReader(open(P/'huc-context.csv')));assert len(ctx)==540 and sum(bool(x['soil'] and x['rain60'])for x in ctx)==320
 print('Frozen inventory/source hashes, 16 small basins, 540 HUC12 geometries and 320 paired context units validated.')
if __name__=='__main__':main()

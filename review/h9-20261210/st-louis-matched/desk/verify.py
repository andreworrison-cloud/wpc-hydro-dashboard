"""Check local-file viewer in headless Chromium; pass --chrome /path/to/chrome if needed."""
from pathlib import Path
import argparse,json
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--chrome');parser.add_argument('--snapshot',action='store_true');args=parser.parse_args()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=args.chrome,args=['--no-sandbox','--disable-dev-shm-usage'])
 page=b.new_page(viewport=dict(width=1350,height=1010),device_scale_factor=1.2);errors=[];remote=[]
 page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:remote.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
 page.goto((P/'st-louis-desk.html').as_uri())
 def ready():page.wait_for_function('document.documentElement.dataset.complete===String(seq)')
 ready()
 def choose(id,v):page.select_option('#'+id,str(v));ready()
 def url(id):return page.locator('#'+id).evaluate('x=>x.toDataURL()')
 assert '5.17×' in page.inner_text('#context') and 'Grand Glaize' in page.inner_text('#names')
 default=page.locator('#clock').input_value()
 for i in range(len(page.locator('#clock option').all())):
  choose('clock',i);g=page.evaluate("""()=>{let f=D.frames[+$('clock').value],cut='2022-07-26T'+f.clock+':00Z';return [f.post,f.clock,D.warn.filter(w=>w.start<=cut&&cut<w.end&&w.em&&intersects(w.geo)).length]}""")
  assert g[0]<=g[1]+':00'
  if g[1]=='08:35':assert g[2]==0
  if g[1]=='08:36':assert g[2]>=1
 choose('clock',default);ga=url('cg');fa=url('cf');choose('window','09_12');assert ga==url('cg') and fa!=url('cf');choose('window','03_09')
 choose('ground','imperv');assert url('cg')!=ga;choose('ground','prior');choose('ground','sat');assert url('cg')==ga
 ra=url('cr');choose('radar','age');assert url('cr')!=ra;choose('radar','amount')
 page.check('#reports');ready();assert ga!=url('cg');page.uncheck('#reports');ready()
 page.uncheck('#warn');ready();assert ga!=url('cg');page.check('#warn');ready()
 for i in range(len(page.locator('#pair option').all())):
  choose('pair',i);assert len(page.locator('#stats tr').all())==7 and page.locator('#chart path').count()>5
 choose('pair',0);page.locator('#reports').blur()
 if args.snapshot:page.screenshot(path=P/'desk-snapshot.png',full_page=True)
 page.set_viewport_size(dict(width=380,height=800));ready();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not errors and not remote,(errors,remote)
 print('PASS: stepped through all 14 clocks and 5 matched pairs; tested archive and FFW-emergency timing, negative/masked forecast independent of H9, field selectors, overlay visibility, offline requests, 380px layout and JS errors.')
 b.close()

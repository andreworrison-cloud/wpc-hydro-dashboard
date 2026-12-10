"""Verify offline desk replay using Chromium and Playwright. No remote requests are allowed."""
import argparse,csv
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parent;P=D.parent
p=argparse.ArgumentParser();p.add_argument('--chrome',required=True);p.add_argument('--snapshot',action='store_true');a=p.parse_args()
counts=list(csv.DictReader((P/'rain/minute-counts.csv').open()));num=0
with sync_playwright() as pl:
 b=pl.chromium.launch(executable_path=a.chrome,headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1200,'height':1000},device_scale_factor=1.25);errors=[];net=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:net.append(r.url) if r.url.startswith(('http:','https:')) else None);page.goto((P/'shift-review.html').as_uri());page.wait_for_function('document.documentElement.dataset.complete');
 def settime(v):page.locator('#t').evaluate('(x,t)=>{x.value=t;x.dispatchEvent(new Event("input"))}',v)
 for i in range(6):
  page.select_option('#shift',str(i));cs=counts[i*360:(i+1)*360];assert len(cs)==360
  for m in (0,240,359):
   settime(m);s0=page.locator('#ground').inner_html()
   for ix,k in enumerate(['latest','age30','age60']):
    page.select_option('#mode',str(ix));f=float(page.locator('#foot').inner_text().split('%')[0]);assert abs(f-100*int(cs[m][k])/int(cs[m]['valid_cells']))<.050001 and page.locator('#ground').inner_html()==s0;num+=1
   page.select_option('#mode','3');assert page.locator('#ground').inner_html()==s0 and 'Original desk receipt unverified' in page.locator('#rtime').inner_text();num+=1
   page.select_option('#gfield','imperv');imp=page.locator('#ground').inner_html();assert imp!=s0 and 'impervious' in page.locator('#gcall').inner_text();
   for option in range(4):
    page.select_option('#mode',str(option));assert page.locator('#ground').inner_html()==imp;num+=1
   page.select_option('#gfield','sat');assert page.locator('#ground').inner_html()==s0
   assert page.locator('#time').inner_text()==cs[m]['utc'][11:16]+'Z'
 page.select_option('#shift','1');settime(344);page.check('#reports');assert '0 in-box' in page.locator('#warnings').inner_text();settime(345);assert '1 in-box' in page.locator('#warnings').inner_text();settime(359);assert '2 in-box' in page.locator('#warnings').inner_text();page.uncheck('#reports');page.select_option('#shift','5');page.select_option('#site','07019175');assert 'No approved' in page.locator('#streamLabel').inner_text();page.select_option('#shift','1');page.select_option('#site','07010061');settime(240);page.check('#outcome');assert 'Peak rise' in page.locator('#outcomeText').inner_text();page.uncheck('#outcome');assert 'Peak rise' not in page.locator('#outcomeText').inner_text();page.select_option('#mode','2');page.locator('#mode').blur()
 if a.snapshot:page.screenshot(path=D/'april-04-desk.png',full_page=True)
 page.set_viewport_size({'width':380,'height':850});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not net and not errors,(net,errors);print(f'PASS {num} clock/mode/shift render checks; unchanged ground; delayed bulletins; approved-only hydrographs; verification toggle; no external requests or page errors; mobile fit.');b.close()

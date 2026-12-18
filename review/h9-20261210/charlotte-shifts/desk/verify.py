"""Exercise supported controls on six shifts offline. Uses Chromium, Playwright, native rain API."""
import csv,json,sys,argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parent;P=D.parent;sys.path.insert(0,str(P/'rain'));from replay import Radar,sec
p=argparse.ArgumentParser();p.add_argument('--chrome',required=True);p.add_argument('--snapshot',action='store_true');a=p.parse_args()
def rd(path):
 with (P/path).open() as f:return list(csv.DictReader(f))
counts=rd('rain/minute-counts.csv');shifts=rd('cohort/shifts.csv');reports=rd('impact/reports.csv');flow=rd('flow/response.csv');stations=rd('basins/stations.csv');modes=['latest','age30','age60','h1','h3'];checks=0;points=0;tested_reports=0
with sync_playwright() as pl:
 b=pl.chromium.launch(executable_path=a.chrome,headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1200,'height':1000},device_scale_factor=1.25);errors=[];net=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:net.append(r.url) if r.url.startswith(('http:','https:')) else None);page.goto((P/'shift-review.html').as_uri());page.wait_for_function('document.documentElement.dataset.complete')
 def settime(v):page.locator('#t').evaluate('(x,t)=>{x.value=t;x.dispatchEvent(new Event("input"))}',v)
 for i,sh in enumerate(shifts):
  page.select_option('#shift',str(i));sid=sh['shift_id'];rad=Radar(sid);start=sec(sh['start_utc']);cs=counts[i*360:(i+1)*360];assert len(cs)==360 and all(c['shift_id']==sid for c in cs)
  site=stations[i%len(stations)];page.select_option('#site',site['site']);xx=float(site['lon']);yy=float(site['lat']);ri=int((rad.lat[0]+.005-yy)*100+1e-8);ci=int((xx-rad.lon[0]+.005)*100+1e-8)
  for m in (0,180,359):
   settime(m);s0=page.locator('#ground').inner_html();depth,_,_=rad.depths(start+m*60)
   for ix,k in enumerate(modes):
    page.select_option('#mode',str(ix));val=float(page.locator('#foot').inner_text().split('%')[0]);assert abs(val-100*int(cs[m][k])/int(cs[m]['valid_cells']))<=.050001 and page.locator('#ground').inner_html()==s0;checks+=1
    if ix in (3,4):
     label=page.locator('#point').inner_text();assert abs(float(label.split(': ')[1].split(' in')[0])-float(depth[k][ri,ci]))<=.0005001;points+=1
   page.select_option('#mode','5');assert page.locator('#ground').inner_html()==s0;assert ('Original desk receipt unverified' in page.locator('#rtime').inner_text()) or (page.locator('#foot').inner_text()=='Forecast unavailable');checks+=1
   page.select_option('#gfield','imperv');imp=page.locator('#ground').inner_html();assert imp!=s0 and 'impervious' in page.locator('#gcall').inner_text()
   for option in range(6):page.select_option('#mode',str(option));assert page.locator('#ground').inner_html()==imp;checks+=1
   page.select_option('#gfield','sat');assert page.locator('#time').inner_text()==cs[m]['utc'][11:16]+'Z'
  for row in (r for r in cs if int(r['valid_cells'])==0):
   settime(int((sec(row['utc'])-start)/60));page.select_option('#mode','4');assert 'unavailable at this desk minute' in page.locator('#foot').inner_text() and 'stale' in page.locator('#rtime').inner_text()
  for r in reports:
   if r['shift_id']==sid and r['bulletin_issue_utc']:
    boundary=int((sec(r['bulletin_issue_utc'])-start)/60)
    for m in [j for j in (boundary-1,boundary) if 0<=j<360]:
     settime(m);expect=sum(x['shift_id']==sid and x['bulletin_issue_utc'] and sec(x['bulletin_issue_utc'])<=start+m*60 for x in reports);assert f'{expect} in-box' in page.locator('#warnings').inner_text();tested_reports+=1
 zbest=max(range(len(counts)),key=lambda i:int(counts[i]['h3'])-int(counts[i]['age60']));idx=zbest//360;sh=shifts[idx];sid=sh['shift_id'];site=next(r['site'] for r in flow if r['shift_id']==sid and r['eligible']=='1');page.select_option('#shift',str(idx));page.select_option('#site',site);page.select_option('#mode','4');# Choose a clock with strongest area coverage for the default display snapshot.
 cs=counts[idx*360:idx*360+360];minute=zbest%360;settime(minute);page.check('#outcome');assert 'Peak rise' in page.locator('#outcomeText').inner_text();page.uncheck('#outcome');assert 'Peak rise' not in page.locator('#outcomeText').inner_text()
 page.locator('#radar').click(position={'x':230,'y':133});assert 'Selected cell' in page.locator('#point').inner_text();page.select_option('#site',site);page.locator('#mode').blur()
 if a.snapshot:page.screenshot(path=D/'charlotte-desk.png',full_page=True)
 page.set_viewport_size({'width':380,'height':850});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not errors and not net,(errors,net);print(f'{checks} clock/mode/field browser checks; {points} independent source-cell depths; {tested_reports} issue-time boundary checks; hydrograph, map click, narrow layout, offline/no errors. Snapshot shift {sid} minute {minute}.');b.close()

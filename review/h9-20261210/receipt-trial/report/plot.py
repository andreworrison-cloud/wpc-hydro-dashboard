"""Render a PNG of the saved, on-time rainfall decisions. Never reconstruct a missing slot."""
from __future__ import annotations
import argparse,json
from datetime import datetime,timedelta
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from summarize import METROS,UTC,compute,dt
MODES=[('latest','Latest 15 min','≥0.25 in in the latest 15-min estimate','#a74722'),
       ('age60','Burst in prior hour','≥0.25 in in any eligible 15 min','#ae6412'),
       ('h1','1-hour accumulation','≥0.50 in over four quarter-hours','#00758e'),
       ('h3','3-hour accumulation','≥1.00 in over twelve quarter-hours','#6743a3')]
COLORS={'unknown':'#f8dba9','missed':'#bac6d1','pending':'#e0e7ee','future':'#eef2f6','normal':'#ffffff'}
def points(state,cut):
 s=compute(state,cut);rows=s['slots'];plan=s['plan']
 clocks={dt(c['at_utc']):c for f in sorted((state/'decision/clocks').glob('*.json')) if dt((c:=json.loads(f.read_text()))['at_utc'])<=cut}
 if not any(r.get('decision_utc') for r in rows):raise ValueError('no observed decision in this session; no rainfall plot created')
 ret={m:[] for m in METROS}
 for row in rows:
  at=dt(row['decision_utc']);slot=dt(row['slot_utc']) or at
  for m in METROS:
   k=row['metros'][m]
   status={'unknown_coverage':'unknown','unknown_no_on_time_decision':'missed','pending_current_slot':'pending','future':'future'}.get(k,'normal')
   values={}
   if at is not None and status=='normal':
    v=clocks[at]['metros'][m];n=v['common_valid']
    if n<=0:raise ValueError('scored coverage with no common cells')
    for key,*_ in MODES:
     z=v['modes'][key]['cells_at_mark_on_common']
     if z is None or not 0<=z<=n:raise ValueError('invalid common-support count')
     values[key]=100*z/n
   ret[m].append(dict(slot=slot,at=at,status=status,values=values))
 if plan:start=dt(plan['first_slot_utc']);end=dt(plan['last_slot_utc'])+timedelta(minutes=5);boundary=dt(plan.get('evaluation_start_utc'))
 else:
  instants=[dt(r['decision_utc']) for r in rows];start=min(instants)-timedelta(seconds=30);end=max(instants)+timedelta(seconds=30);boundary=None
 return s,ret,start,end,boundary
def font(sz,bold=False):
 name='DejaVuSans'+('-Bold' if bold else '')+'.ttf'
 for locator in (name,str(Path('/usr/share/fonts/truetype/dejavu')/name)):
  try:return ImageFont.truetype(locator,sz)
  except OSError:pass
 try:return ImageFont.load_default(size=sz)
 except TypeError:return ImageFont.load_default()
def draw(state,cut,out):
 s,data,start,end,boundary=points(state,cut);plan=s['plan'];W,H=1640,1000;img=Image.new('RGB',(W,H),'#f4f7fa');d=ImageDraw.Draw(img)
 navy='#162d40';muted='#34536a';grid='#dbe3e9'
 def tx(x,y,msg,sz=17,bold=False,col=navy,anchor='la'):d.text((x,y),msg,font=font(sz,bold),fill=col,anchor=anchor)
 tx(48,26,'How much of each metro crossed the rainfall benchmarks?',38,True)
 tx(50,81,'H9 silent trial  /  MRMS radar  /  '+('UTC session: ' if plan else 'Unscheduled spot checks: ')+start.strftime('%b %d %Y %H:%M')+' – '+end.strftime('%H:%MZ')+'   •   Report as of '+cut.strftime('%b %d %H:%MZ'),19,col=muted)
 mx=max([v for m in data.values() for p in m for v in p['values'].values()] or [0]);top=next(t for t in (.25,.5,1,2,5,10,20,40,60,80,100) if mx<=t)
 fmt=lambda v:('%g'%v)+'%'
 for c,(m,name) in enumerate(METROS.items()):
  x0=48+c*794;left=x0+61;right=x0+739;width=right-left;span=(end-start).total_seconds()
  def X(t):return left+(t-start).total_seconds()/span*width
  tx(x0,131,name,28,True);tx(x0,173,'Percent of common valid metro grid cells • same scale in both metros',16,col=muted)
  if boundary is not None:
   xb=max(left,min(right,X(boundary)))
   if xb>left:
    d.rectangle((left,211,xb,235),fill='#cfe0ea')
    if xb-left>115:tx((left+xb)/2,223,'WARM-UP',13,True,anchor='mm')
   if right>xb:
    d.rectangle((xb,211,right,235),fill='#c2e4d6')
    if right-xb>135:tx((xb+right)/2,223,'EVALUATION',13,True,anchor='mm')
  else:
   d.rectangle((left,211,right,235),fill='#d9e6ee');tx((left+right)/2,223,'OBSERVED SPOTS ONLY  •  NO SCHEDULED COVERAGE',13,True,anchor='mm')
  for j,(mkey,label,sub,col) in enumerate(MODES):
   y=264+j*140;hi=y+34;lo=y+113
   tx(x0,y,label,18,True,col);tx(x0+217,y+2,sub,15,col=muted)
   d.rectangle((left,hi,right,lo),fill='white')
   for pt in data[m]:
    status=pt['status']
    if status=='normal':continue
    if plan:
     aa=X(pt['slot']);bb=X(pt['slot']+timedelta(minutes=5))
     d.rectangle((aa,hi,bb,lo),fill=COLORS[status])
     # Additional diagonal symbols keep late/incomplete data visibly different in grayscale.
     if status in ('missed','unknown') and bb-aa>=4:
      for yy in range(hi+5,lo,14):
       d.line((aa+1,yy+2,min(aa+5,bb-1),yy-2 if status=='unknown' else yy+2),fill='#ac7026' if status=='unknown' else '#6e7e8b')
   for ratio in (0,.5,1):
    yy=lo-ratio*(lo-hi);d.line((left,yy,right,yy),fill=grid);tx(left-7,yy,fmt(ratio*top),13,col=muted,anchor='rm')
   if boundary and left<X(boundary)<right:d.line((X(boundary),hi,X(boundary),lo),fill='#4f776c',width=1)
   prev=None
   for pt in data[m]:
    if mkey not in pt['values']:prev=None;continue
    xx=X(pt['at']);yy=lo-pt['values'][mkey]/top*(lo-hi)
    if prev is not None and plan and pt['at']-prev[2]<=timedelta(minutes=8):d.line((prev[0],prev[1],xx,yy),fill=col,width=3)
    d.ellipse((xx-2,yy-2,xx+2,yy+2),fill=col);prev=(xx,yy,pt['at'])
  ticks=[start,end]
  if span>=3600:
   step_n=1 if span<=6*3600 else 2
   cur=start.replace(minute=0,second=0,microsecond=0)+timedelta(hours=1)
   while cur<end:
    if cur.hour%step_n==0 and (end-cur).total_seconds()>span*.075 and (cur-start).total_seconds()>span*.075:ticks.append(cur)
    cur+=timedelta(hours=1)
  for tick in ticks:tx(X(tick),818,tick.strftime('%H:%M' if span>=300 else '%H:%M:%S'),14,col=muted,anchor='ma')
  tx((left+right)/2,847,'Actual decision time (UTC)',16,True,col=muted,anchor='ma')
 d.line((48,888,W-48,888),fill='#cad6df')
 x=48
 for status,title,w in [('unknown','Insufficient/stale data',302),('missed','Missing or late slot',276),('pending','Pending slot',199),('future','Future slot',174)]:
  d.rectangle((x,909,x+22,929),fill=COLORS[status],outline='#8a99a8');tx(x+32,909,title,16);x+=w
 tx(48,952,'Dots use fields validated by the collector at that time. Zero means no cells crossed that benchmark; shaded gaps are not zero.',16,col=muted)
 out.parent.mkdir(parents=True,exist_ok=True);img.save(out,format='PNG',optimize=True)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--state',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--as-of');a=p.parse_args();cut=dt(a.as_of) if a.as_of else datetime.now(UTC);draw(a.state,cut,a.out)
if __name__=='__main__':main()

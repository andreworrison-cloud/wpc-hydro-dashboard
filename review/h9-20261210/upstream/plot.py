"""Review figure: same samples, compare magnitude and geographic ranking."""
import csv
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
P=Path(__file__).resolve().parent
rows=[r for r in csv.DictReader((P/'scores.csv').open()) if r['region']=='all']
im=Image.new('RGB',(1800,1050),'#f4f7f9');d=ImageDraw.Draw(im)
def f(n,b=False):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def txt(x,y,s,n=26,b=False,fill='#203846',anchor=None):d.text((x,y),s,font=f(n,b),fill=fill,anchor=anchor)
txt(72,55,'H9 RESEARCH  /  TWO NEW TERRAIN REGIMES',24,True,'#277883')
txt(72,105,'Response magnitude improves; basin ranking does not',49,True)
txt(72,175,'Blue Ridge + west-central Florida  •  model trained on four earlier metros  •  2025 wet-weather windows',26)
labels=['Rain + 15-min burst','+ Ground','+ Ground + slope','+ Ground + prior rain','+ Ground + prior + 1h']
colors=['#547487','#507c68','#507c68','#197b90','#197b90']
for x0,x1,title,subtitle in [(70,1000,'Magnitude error','Mean absolute error • smaller is better'),(1030,1730,'Geographic order','Median wet-window Spearman rank correlation')]:
 d.rounded_rectangle((x0,250,x1,850),radius=16,fill='white',outline='#d6e0e3',width=2)
 txt(x0+30,278,title,33,True);txt(x0+30,325,subtitle,23)
for i,(model,lab,col) in enumerate(zip([r['model'] for r in rows[:5]],labels,colors)):
 a=next(r for r in rows if r['model']==model and r['wet_only']=='0')
 w=next(r for r in rows if r['model']==model and r['wet_only']=='1')
 y=392+i*79
 txt(100,y,lab,24,True)
 for j,(r,fill) in enumerate(((a,'#a6bbc3'),(w,col))):
  v=float(r['mae']); yy=y+j*24; left=450; width=int(400*v/1.25)
  d.rectangle((left,yy,left+width,yy+18),fill=fill);txt(left+width+12,yy-3,f'{v:.3f}',19)
 xx=1060;v=float(w['median_rho']);d.rectangle((xx,y+8,xx+int(v*920),y+37),fill=col)
 txt(xx+int(v*920)+12,y+8,f'{v:.3f}',23)
 txt(1653,y+12,w['first_match']+'/4',23,True,anchor='ra')
txt(1080,790,'Largest-response basin first (right)',20,False)
d.rectangle((100,794,126,812),fill='#a6bbc3');txt(138,790,'All 75 basins × windows',20)
d.rectangle((415,794,441,812),fill='#197b90');txt(453,790,'25 wet observations',20)
txt(75,888,'Completed rainfall can occur after the observed stream peak. The result is retrospective.',24)
txt(75,926,'Four rankable wet windows; no claim about warning skill, lead time or a national susceptibility score.',24)
txt(75,982,'Wet subset: basin-average 6-h MRMS Pass 2 ≥ 0.20 in. Ground: earlier NWM saturation + impervious cover.',21,False,'#506873')
im.save(P/'upstream-review.png')


'use strict'
const $=id=>document.getElementById(id), el=$('map'), ctx=el.getContext('2d'), D=Math.PI/180
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(v,hi))
const esc=x=>String(x).replace(/[<>&"']/g,v=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[v]))
const stamp=t=>new Date(t*1000).toISOString(), hm=t=>stamp(t).slice(11,16)+'Z'
const day=t=>new Date(t*1000).toLocaleString('en-GB',{timeZone:'UTC',day:'numeric',month:'short',year:'numeric'})
const valid=v=>typeof v==='number'&&Number.isFinite(v)
const fmt=(v,n=1,u='')=>valid(v)?v.toFixed(n)+u:'Unavailable'
const plus=(v,n=1,u='')=>!valid(v)?'Unavailable':(v>0?'+':'')+fmt(v,n,u)
const inch=v=>valid(v)?fmt(v,2,'″'):'—'
const pc=v=>fmt(v,1,'%')
const row=(k,v)=>`<div class="stat"><span>${k}</span><b>${v}</b></div>`
const grey='#dadee1', teals=['#f3dfb0','#cddcb3','#86c8b5','#369f99','#176e81','#283d70']
const rsm=['#966e46','#d2be78','#aad782','#5abe78','#23b9be','#2d7de6','#1432aa','#7d00af']
const change=['#9c3e22','#d97a37','#f4bd7b','#f9f7e8','#a2d9cb','#2c999d','#22518b']
const field=(label,breaks,colors,keys,unit)=>({label,breaks,colors,keys:keys.split('|'),unit})
const amounts=title=>field(title,[.05,.25,.5,1,1.5,2],['#edf1ed','#a4d5c3','#46b990','#2a8eaa','#3056a7','#70349c','#be3570'],'<.05|.05–.25|.25–.50|.50–1|1–1.5|1.5–2|≥2','in')
const palette={
 rsm:field('Shallow relative soil moisture',[40,50,60,70,80,90,95],rsm,'<40|40–50|50–60|60–70|70–80|80–90|90–95|≥95','%'),
 day:field('24 h change · 0–10 cm',[-15,-5,-1,1,5,15],change,'<−15|−15 to −5|−5 to −1|−1 to +1|+1 to +5|+5 to +15|≥+15','pp'),
 week:field('7 day change · 0–200 cm',[-5,-2,-.5,.5,2,5],change,'<−5|−5 to −2|−2 to −.5|−.5 to +.5|+.5 to +2|+2 to +5|≥+5','pp'),
 cross:field('Shallow RSM × 24 h change',[],['#f1c58c','#d09562','#925238','#ede9d9','#8bc6b5','#208878','#b4cfee','#447ebc','#452880'],'<60 · drying|60–80 · drying|≥80 · drying|<60 · steady|60–80 · steady|≥80 · steady|<60 · wetting|60–80 · wetting|≥80 · wetting','%'),
 sat:field('NWM soil saturation',[60,65,70,75,80],teals,'<60|60–65|65–70|70–75|75–80|≥80','%'),
 imp:field('NLCD impervious cover',[10,20,30,40,50],['#f6e8cf','#f6c48e','#ed986b','#d3584d','#a12b51','#63204f'],'<10|10–20|20–30|30–40|40–50|≥50','%'),
 slope:field('Mean terrain slope',[.6,.7,.8,1,1.2],['#f7eabe','#dbd797','#a0bf86','#649d7e','#476777','#52386b'],'<0.6|0.6–0.7|0.7–0.8|0.8–1|1–1.2|≥1.2','%')
}



Object.assign(palette,{
 dual:field('Soil saturation × impervious cover',[],['#f0ecdc','#96d4b7','#1e9889','#efb182','#abacb1','#397798','#c6613b','#88517c','#3c245d'],'<65 · <20|65–75 · <20|≥75 · <20|<65 · 20–35|65–75 · 20–35|≥75 · 20–35|<65 · ≥35|65–75 · ≥35|≥75 · ≥35','%'),
 h1:amounts('Radar only · trailing 1 h'),h3:amounts('Radar only · trailing 3 h'),q15:amounts('Radar only · last 15 min'),qpf:amounts('HRRR · 6 h forecast'),
 signed:field('6 h forecast − RFC guidance',[-3,-2,-1,-.25,0,.5,1],['#263e6c','#356b97','#59a6bb','#afdad3','#f1eeda','#ffca72','#f58944','#bf3860'],'<−3|−3 to −2|−2 to −1|−1 to −.25|−.25 to 0|0 to .5|.5 to 1|≥1','in'),
 peak:field('Peak discharge change per drainage area',[0,10,30,70,150,300],['#e2c690','#fbf1c6','#aedfc3','#58b7b4','#40779e','#61529e','#8c285b'],'<0|0–10|10–30|30–70|70–150|150–300|≥300','ft³/s/mi²')
})
let replay=false,verify=false,ready=false,meta,sourcePixels,cases,rgb,shade,shadedKey,
    pin=[-122.021,47.585],focusId,basins=[],states,counties,rivers,border,
    center,zoom=1,scale,cw,ch,mult,drag
const hit=document.createElement('canvas').getContext('2d')
const mode=()=>$(replay?'mode':scouting?'pfield':'field').value
const metro=()=>cases[$('metro').value], shift=()=>metro().shifts[+$('shift').value]
const index=(n,edges)=>edges.reduce((i,t)=>i+Number(n>=t),0)
function category(f,o){
 if(f==='cross')return valid(o.rsm)&&valid(o.day)?index(o.rsm,[60,80])+3*index(o.day,[-1,1]):-1
 if(f==='dual')return valid(o.sat)&&valid(o.imp)?index(o.sat,[65,75])+3*index(o.imp,[20,35]):-1
 return valid(o[f])?index(o[f],palette[f].breaks):-1
}
const n=(Math.sin(29.5*D)+Math.sin(45.5*D))/2,c=Math.cos(29.5*D)**2+2*n*Math.sin(29.5*D)
const R=6371000, rho=lat=>R*Math.sqrt(c-2*n*Math.sin(lat*D))/n,rho0=rho(37.5)
function project([lon,lat]){
 const a=(lon+96)*D*n,r=rho(lat),[l,b,e,t]=meta.bounds
 return [(r*Math.sin(a)-l)*meta.width/(e-l),(t-rho0+r*Math.cos(a))*meta.height/(t-b)]
}
function unproject([x,y]){
 const [l,b,e,t]=meta.bounds,X=l+x*(e-l)/meta.width,Y=rho0-t+y*(t-b)/meta.height
 return [Math.atan2(X,Y)/n/D-96,Math.asin((c-((X**2+Y**2)*n*n/R**2))/(2*n))/D]
}
function vector(t,geom,props){
 const p=new Path2D()
 let a=Infinity,b=Infinity,h=-Infinity,j=-Infinity
 const parts=t==='MultiPolygon'?geom.flat():t==='LineString'?[geom]:geom
 for(const line of parts){
   line.forEach((q,i)=>{
     const [x,y]=project(q)
     a=Math.min(x,a); b=Math.min(y,b); h=Math.max(x,h); j=Math.max(y,j)
     i?p.lineTo(x,y):p.moveTo(x,y)
   })
   if(t.includes('Polygon'))p.closePath()
 }
 return {p,a,b,h,j,...props}
}
function locate([x,y],arr){
 return arr.find(r=>r.a<=x&&x<=r.h&&r.b<=y&&y<=r.j&&hit.isPointInPath(r.p,x,y,'evenodd'))
}
function sample(point){
 const [lon,lat]=unproject(point)
 const x=Math.floor((lon+124.94)/.03),y=Math.floor((52.93-lat)/.03)
 if(x<0||y<0||x>=1929||y>=929)return {}
 const i=4*(x+y*1929),a=sourcePixels
 return {rsm:a[i]===255?null:a[i]/2,day:a[i+1]===255?null:(a[i+1]-127)/2,week:a[i+2]===255?null:(a[i+2]-127)/2}
}
function colorRaster(f){
 if(f===shadedKey)return
 const p=palette[f],g=shade.getContext('2d'),dst=g.createImageData(meta.width,meta.height),d=dst.data
 const lut=p.colors.map(hex=>[1,3,5].map(j=>parseInt(hex.slice(j,j+2),16)))
 const channel={rsm:0,day:1,week:2}[f]
 const bins=Array.from({length:255},(_,i)=>index((i-(channel?127:0))/2,p.breaks))
 for(let i=0;i<d.length;i+=4){
   const v=f==='cross'?(rgb[i]===255||rgb[i+1]===255?null:lut[(rgb[i]>=120)+(rgb[i]>=160)+3*((rgb[i+1]>=125)+(rgb[i+1]>=129))]):lut[bins[rgb[i+channel]]]
   if(v){d[i]=v[0];d[i+1]=v[1];d[i+2]=v[2];d[i+3]=255}
 }
 g.putImageData(dst,0,0);shadedKey=f
}



function clock(s,t){
 const ok=i=>i>=0&&valid(s.valid[i])&&valid(s.receipt[i])&&s.valid[i]<=s.receipt[i]&&s.receipt[i]<=t
 let last=s.valid.length-1
 while(last>=0&&!ok(last))last--
 if(last<0||t-s.valid[last]>22*60)return {last:-1,values:()=>({})}
 return {last,values:r=>{
  function block(n,max=false){
   let val=0
   for(let i=last-n+1;i<=last;i++){
    if(!ok(i)||s.valid[last]-s.valid[i]!==900*(last-i)||!valid(r[i]))return null
    val=max?Math.max(val,r[i]):val+r[i]
   }
   return val
  }
  return {q15:block(1),h1:block(4),h3:block(12),m30:block(2,true),m60:block(4,true)}
 }}
}
function dataset(){
 const s=shift(),t=s.start+(+$('at').value*60),{last,values}=clock(s,t)
 const rows={}
 for(const [id,d] of Object.entries(s.sites)){
   const {peak,peakTime,pass2,after,edge,estimated,reason,radar,...other}=d
   rows[id]={...other,...values(radar),...metro().sites[id],...(verify?{peak,peakTime,pass2,after,edge,estimated,reason}:{})}
 }
 return {s,t,last,rows}
}
const presets={nw:[-120,45.6,3.8],sw:[-113.5,35,3.6],pl:[-98,39,3.1],oh:[-84,38.9,4.3],se:[-84,32.9,3.5],ne:[-74.2,42.4,3.8]}
function reset(){
 if(scouting){const o=example();center=project([o.lon+(+$("example").value===0?.16:0),o.lat]);zoom= Math.min(cw/38,ch/36)/base();return}
 if(replay){
   const a=Math.min(...basins.map(r=>r.a)),b=Math.min(...basins.map(r=>r.b)),h=Math.max(...basins.map(r=>r.h)),j=Math.max(...basins.map(r=>r.j))
   center=[(a+h)/2,(b+j)/2]
   zoom=.78*Math.min(cw/(h-a),ch/(j-b))/base()
 }else{
   let p=presets[$('region').value]
   center=p?project(p):[meta.width/2,meta.height/2];zoom=p?p[2]:1
 }
}
const base=()=>Math.min(cw/meta.width,ch/meta.height)*.985
const screen=([x,y])=>[(x-center[0])*scale+cw/2,(y-center[1])*scale+ch/2]
const world=([x,y])=>[(x-cw/2)/scale+center[0],(y-ch/2)/scale+center[1]]
function fit(){
 cw=el.clientWidth;ch=el.clientHeight;mult=Math.min(3,Math.max(2,window.devicePixelRatio))
 el.width=Math.round(cw*mult);el.height=Math.round(ch*mult)
}
const cities={stl:[['St. Louis',-90.196,38.627],['St. Charles',-90.482,38.785],['Fenton',-90.435,38.513],['Clayton',-90.323,38.642],['Florissant',-90.322,38.79]],clt:[['Charlotte',-80.843,35.227],['Pineville',-80.89,35.087],['Matthews',-80.723,35.116],['Mount Holly',-81.016,35.297],['Harrisburg',-80.65,35.32]]}



function draw(ds){
 if(!ready)return
 scale=base()*zoom
 const [l,t]=world([0,0]),[r,b]=world([cw,ch])
 const visible=s=>s.a<=r&&s.h>=l&&s.b<=b&&s.j>=t
 const field=mode(),key=palette[field],g=ctx
 g.setTransform(mult,0,0,mult,0,0)
 g.fillStyle='#f6f8f8';g.fillRect(0,0,cw,ch)
 g.save()
 g.scale(scale,scale);g.translate(-l,-t);g.lineJoin='round'
 function stroke(p,color,w){g.lineWidth=w/scale;g.strokeStyle=color;g.stroke(p)}
 function fill(p,color){g.fillStyle=color;g.fill(p,'evenodd')}
 if(!replay){
  colorRaster(field)
  g.save();g.clip(border,'evenodd')
  g.fillStyle=grey;g.fillRect(l,t,r-l,b-t)
  g.imageSmoothingEnabled=false
  if(zoom<15)g.drawImage(shade,0,0)
  else{
    const a=unproject([l,t]),b=unproject([r,t]),c=unproject([l,world([cw,ch])[1]]),d=unproject(world([cw,ch]))
    const lon=[a[0],b[0],c[0],d[0]],lat=[a[1],b[1],c[1],d[1]]
    const x0=Math.max(0,Math.floor((Math.min(...lon)+124.94)/.03)-8),x1=Math.min(1929,Math.ceil((Math.max(...lon)+124.94)/.03)+8)
    const y0=Math.max(0,Math.floor((52.93-Math.max(...lat))/.03)-8),y1=Math.min(929,Math.ceil((52.93-Math.min(...lat))/.03)+8)
    const corners=j=>Array.from({length:Math.max(0,x1-x0+1)},(_,k)=>project([-124.94+(x0+k)*.03,52.93-j*.03]))
    let line=corners(y0)
    for(let j=y0;j<y1;j++){
     const next=corners(j+1)
     for(let k=0;k<x1-x0;k++){
       const idx=4*(1929*j+x0+k),v=sourcePixels
       const ix=category(field,{rsm:v[idx]===255?null:v[idx]/2,day:v[idx+1]===255?null:(v[idx+1]-127)/2,week:v[idx+2]===255?null:(v[idx+2]-127)/2})
       if(ix<0)continue
       g.fillStyle=g.strokeStyle=key.colors[ix];g.lineWidth=.6/scale
       g.beginPath();g.moveTo(...line[k]);g.lineTo(...line[k+1]);g.lineTo(...next[k+1]);g.lineTo(...next[k]);g.closePath();g.fill();g.stroke()
     }
     line=next
    }
  }
  g.restore()
 }else fill(border,'#ecf0ee')
 if($('county').checked)for(const s of counties)if(visible(s))stroke(s.p,replay?'#9caeb5':'#11243872',.68)
 if(zoom>2.5)for(const s of rivers)if(visible(s))stroke(s.p,replay?'#8ab6cc':'#356e9a95',replay?2.3:1)
 for(const s of states)if(visible(s)){
   stroke(s.p,'#ffffffb0',replay?3:2)
   stroke(s.p,'#263b50',replay?1.4:.88)
 }
 if(replay){
  ds=ds||dataset()
  for(const s of [...basins].reverse()){
   fill(s.p,key.colors[category(field,ds.rows[s.id])]||grey)
   stroke(s.p,'#2d4658',1.2)
  }
  const sel=basins.find(s=>s.id===focusId)
  stroke(sel.p,'#fff',4.6);stroke(sel.p,'#10202c',2.2)
 }
 g.restore()
 function dot(q,r,color,edge='#fff',width=1.6){
  let [x,y]=screen(project(q));g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fillStyle=color;g.fill()
  g.strokeStyle=edge;g.lineWidth=width;g.stroke()
 }
 function label(word,xy,size,color){
  const [x,y]=xy
  g.font=`600 ${size}px "Segoe UI",Arial,sans-serif`;g.textAlign='center'
  const w=g.measureText(word).width/2
  if(x<w||x>cw-w||y<14||y>ch-4)return
  g.strokeStyle='#ffffffea';g.lineWidth=3;g.lineJoin='round';g.strokeText(word,x,y)
  g.fillStyle=color;g.fillText(word,x,y)
 }
 if(replay){
  for(const [name,x,y] of cities[$('metro').value])label(name,screen(project([x,y])),cw>550?14:12,'#415663')
  for(const s of basins)dot(ds.rows[s.id].point,s.id===focusId?6:3.2,'#132b3c')
  if(verify)for(const q of ds.s.reports)dot(q.point,5.4,'#df3381','#fff',2)
 }else{
   if(zoom>=2.5&&!scouting)for(const s of states)if(visible(s)&&(s.h-s.a)*scale>60)label(s.abbr,screen([(s.a+s.h)/2,(s.b+s.j)/2]),13,'#122e47')
   if(scouting)plotStudy(dot,label)
   else if(pin){dot(pin,7,'#fff','#182e43',2);dot(pin,3.6,'#182e43','#fff',1)}
 }
 const km=meta.bounds[2]-meta.bounds[0],ppk=scale*meta.width*1000/km
 const d=[1000,500,250,100,50,25,10,5,2,1,.5,.2,.1].find(x=>x*ppk<=Math.min(110,cw*.26))
 if(d){
   let x=cw-16-d*ppk,y=ch-15
   g.fillStyle='#ffffffdb';g.fillRect(x-6,y-24,d*ppk+12,32)
   g.fillStyle='#193247';g.fillRect(x,y,d*ppk,2.5)
   label(`${d} km`,[x+d*ppk/2,y-5],12,'#213747')
 }
}
function legend(){
 const p=palette[mode()],matrix=!p.breaks.length
 $('legend').innerHTML=`<div class="row"><div class="leghead">${p.label} · ${p.unit}</div><span class="key sub"><i></i>Unavailable</span></div>
 <div class="${matrix?'swatches':'bar'}">${p.keys.map((k,i)=>`<span style="border-color:${p.colors[i]}">${k}</span>`).join('')}</div>`
}
function nationPanel(){
 const p=pin&&project(pin),place=p&&locate(p,counties),o=place?sample(p):{}
 const label=place?`${esc(place.name)}, ${esc(place.abbr)}`:pin?'Outside the study area':'Inspect a location'
 const v=category('cross',o)
 const msg=mode()==='week'?'The deep layer spans 0–200 cm. Compare its slower change with the shallow response over the last day.':mode()==='cross'?'Read across for increasing moisture. Rows show drying below −1 pp, little change from −1 to under +1 pp, and wetting from +1 pp.':'The same rainfall can fall on very different ground. Compare the shallow moisture with the changes below.'
 $('inspect').innerHTML=`<div class="kicker">Selected location</div><h3>${label}</h3>
 <div class="sub">${pin?`${Math.abs(pin[1]).toFixed(3)}°${pin[1]>=0?'N':'S'} &nbsp; ${Math.abs(pin[0]).toFixed(3)}°${pin[0]<0?'W':'E'}`:'Click inside a state'}</div>
 <section><h4>Shallow moisture · 0–10 cm</h4>
 <div class="big">${pc(o.rsm)}</div>
 <div class="gauge">${rsm.map((x,i)=>`<i style="background:${x};flex:${[40,10,10,10,10,10,5,5][i]}"></i>`).join('')}${valid(o.rsm)?`<b style="left:${o.rsm}%"></b>`:''}</div>
 <div class="row sub"><span>0%</span><span>Relative soil moisture</span><span>100%</span></div></section>
 <section><h4>Moisture change</h4>
 ${row('24 h · 0–10 cm',plus(o.day,1,' pp'))}${row('7 days · 0–200 cm',plus(o.week,1,' pp'))}
 <p class="sub">pp = percentage points</p></section>
 <div class="note">${v>=0?`<b>${['Drying','Little change','Wetting'][Math.floor(v/3)]} over 24 hours.</b> ${msg}`:'No paired shallow fields at this location. Choose another cell.'}</div>
 <section><h4>Explore cases</h4><div class="chips"><button id="toOR">Tillamook · 18 Dec forecast</button></div>
 <div class="chips"><button id="toSTL">St. Louis · 4 Apr</button><button id="toCLT">Charlotte · 9 May</button></div></section>`
 $('toOR').onclick=()=>enter(false,null,true)
 $('toSTL').onclick=()=>enter(true,'stl')
 $('toCLT').onclick=()=>enter(true,'clt')
}



const tri=rows=>`<div class="values">${rows.map(([label,v])=>`<div><span>${label}</span><b>${v}</b></div>`).join('')}</div>`
const when=s=>s?s.slice(5,10)+' '+s.slice(11,16)+'Z':'—'
const flag=o=>[o.estimated?'estimated peak':'',o.edge?'near window end':''].filter(Boolean).join(' · ')
function basinPanel(ds){
 const {s,t,last,rows}=ds,o=rows[focusId],sl=metro().sites
 $('date').textContent=`${day(s.start)} · ${hm(s.start)} – ${hm(s.start+21600)}`
 $('flag').textContent=verify?'Archive · outcomes shown':'Archive · outcomes hidden'
 $('clock').textContent=`Replay ${hm(t)}`
 $('available').textContent=last<0?'No current radar quarter':`Rain through ${hm(s.valid[last])} · archived ${stamp(s.receipt[last]).slice(11,19)}Z`
 $('prev').disabled=+$('at').value===0;$('next').disabled=+$('at').value===359
 const q=valid(o.signed)?`${Math.abs(o.signed).toFixed(2)}″ ${o.signed>=0?'above':'below'} guidance`:'No comparison'
 const peak=valid(o.peak)?`${row('Peak ΔQ / area',plus(o.peak,1))}<p class="sub">ft³/s/mi² · ${when(o.peakTime)} ${flag(o)?'· '+flag(o):''}</p>`:`<p class="sub">Peak excluded · ${esc(o.reason||'incomplete record')}</p>`
 const old=$('sitePick')===document.activeElement
 $('inspect').innerHTML=`<label class="kicker">Selected drainage<select id="sitePick">${Object.entries(sl).map(([k,z])=>`<option value="${k}" ${focusId===k?'selected':''}>${esc(z.name)}</option>`).join('')}</select></label>
 <div class="sub" style="margin-top:.5rem">USGS ${focusId} · ${fmt(o.area,2)} mi²</div>
 <section><h4>Ground before the shift</h4>${tri([['Saturation',pc(o.sat)],['Impervious',pc(o.imp)],['Slope',fmt(o.slope,2,'%')]])}</section>
 <section><h4>Six-hour forecast · inches</h4>
 ${tri([['HRRR',inch(o.qpf)],['RFC FFG',inch(o.ffg)],['Difference',valid(o.signed)?plus(o.signed,2,'″'):'—']])}
 <p class="smallrow">${q}</p><p class="sub">${pc(o.coverage)} shared area · ${valid(o.signed)?'older FFG reference '+hm(s.start-21600):'90% required'}</p></section>
 <section><h4>Basin rain · radar only</h4>
 ${tri([['Last 15 min',inch(o.q15)],['Past 1 h',inch(o.h1)],['Past 3 h',inch(o.h3)]])}
 ${row('Max 15 min in 30 / 60 min',`${inch(o.m30)} / ${inch(o.m60)}`)}</section>
 ${verify?`<section><h4>Later evidence · full shift</h4>${row('Pass 2 · 6 h / next 6 h',inch(o.pass2)+' / '+inch(o.after))}${peak}</section>`:''}
 <button class="action" id="reveal">${verify?'Hide verification':'Reveal verification'}</button>`
 $('sitePick').onchange=e=>selectSite(e.target.value)
 if(old)$('sitePick').focus({preventScroll:true})
 $('reveal').onclick=()=>{setVerify(!verify);update();$('reveal').focus({preventScroll:true})}
}



function comparison(ds){
 const {rows,s}=ds
 const tr=Object.entries(rows).map(([id,o])=>`<tr class="${id===focusId?'selected':''}">
 <td><button data-site="${id}">${esc(o.name)}</button></td>
 ${[pc(o.sat),pc(o.imp),fmt(o.slope,2,'%'),inch(o.qpf),inch(o.ffg),plus(o.signed,2,'″'),inch(o.q15),inch(o.h1),inch(o.h3),...(verify?[inch(o.pass2),inch(o.after),plus(o.peak,1)+(o.estimated?' *':'')+(o.edge?' †':'')]:[])].map(v=>`<td>${v==='Unavailable'?'—':v}</td>`).join('')}</tr>`).join('')
 const reports=s.reports.map(o=>`<li><a href="${esc(o.link)}" target="_blank" rel="noopener">${esc(o.place)}</a> · occurred ${when(o.date)} · bulletin ${when(o.issued)}</li>`).join('')
 const sc=$('review').querySelector('.flow')?.scrollLeft||0
 $('review').innerHTML=`<div class="row"><h3>Compare drainages</h3><span class="sub">Select a creek to highlight it · — = unavailable</span></div>
 <p class="explain">HRRR ${hm(s.start-10800)} run and RFC ${hm(s.start-21600)} reference cover the same six-hour duration. A negative difference does not rule out a local response.</p>
 <div class="flow"><table><thead><tr>${['Drainage','Soil','Built','Slope','QPF','FFG','QPF − FFG','15 min','1 h','3 h',...(verify?['Pass 2','Next 6 h','ΔQ / mi²']:[])].map(k=>`<th>${k}</th>`).join('')}</tr></thead><tbody>${tr}</tbody></table></div>
 <p class="sub">Dark circles mark gauge outlets. Rain and guidance are basin averages in inches. The radar columns end at the last available quarter-hour; they can include pre-shift rain.</p>
 ${verify?`<div class="note"><h4>Later verification · ${s.reports.length} flash flood reports in the study area</h4>
 ${reports?`<ul>${reports}</ul>Pink circles locate reports, not necessarily at the stream gauges. Times are month-day UTC.`:'No matched reports in this archive sample. Lack of a report does not establish that flooding was absent.'}
 <p style="margin-top:.65rem">ΔQ / mi² is the peak change in approved discharge (ft³/s/mi²) through six hours after shift end. The next six hours of rain can affect the peak. * Estimated peak. † Near the end of the response window.</p></div>`:
 `<div class="note">Review the storm without seeing its outcome. Use <b>Reveal verification</b> for later gauge-adjusted rain, stream response and public reports. Changing the shift hides them again.</div>`}`
 $('review').querySelector('.flow').scrollLeft=sc
 $('review').querySelectorAll('button').forEach(b=>b.onclick=()=>{selectSite(b.dataset.site);$('frame').scrollIntoView({block:'center'})})
}
function selectSite(id){focusId=id;update()}
function setVerify(v){
 verify=v
 if(!v&&$('mode').value==='peak')$('mode').value='sat'
 $('mode').querySelector('[value=peak]').disabled=!v
}
function update(){
 if(!ready)return
 $('hover').hidden=true
 const ds=replay?dataset():null
 legend();draw(ds)
 if(replay){basinPanel(ds);comparison(ds)}else if(scouting){forecastPanel();forecastReview()}else nationPanel()
}
function setMetro(id){
 $('metro').value=id
 const m=metro()
 $('shift').innerHTML=m.shifts.map((s,i)=>`<option value="${i}">${day(s.start)} · ${hm(s.start)}</option>`).join('')
 $('shift').value=id==='stl'?'1':'3'
 focusId=id==='stl'?'06936475':'0214295600'
 $('at').value=id==='stl'?235:35
 basins=Object.entries(m.sites).map(([id,r])=>vector(r.geo.type,r.geo.coordinates,{id,area:r.area})).sort((a,b)=>a.area-b.area)
 setVerify(false);reset();update()
}
function enter(v,metroId,scout=false){
 if(!ready)return
 scouting=scout;$('pselect').hidden=!scout
 replay=v;document.body.classList.toggle('replay',v)
 for(const k of ['bselect','timeline','review'])$(k).hidden=!v
 $('nselect').hidden=v||scout;$('review').hidden=!v&&!scout
 for(const k of ['nation','basin','search'])$(k).setAttribute('aria-pressed',k===(v?'basin':scout?'search':'nation')?'true':'false')
 $('eyebrow').textContent=v?'2025  /  HISTORICAL CASES':'FROZEN ANALYSIS'
 $('title').textContent=v?'Six-hour basin replay':'Antecedent moisture'
 $('hint').textContent=v?'Select a drainage · drag to pan':'Click to inspect · drag to pan'
 el.setAttribute('aria-label',v?'Select a basin by map or drainage menu':'National moisture map. Click for local values.')
 $('src').textContent=v?'NWM · NLCD · MERIT · MRMS · HRRR · RFC FFG · USGS · NWS / IEM':'NASA SPoRT-LIS · 0.03° native grid · Albers equal area · Census / Plotly · Natural Earth'
 fit()
 if(scout){
   $('title').textContent='Forecast case search'
   $('eyebrow').textContent='18–19 DEC 2026  /  RESEARCH'
   $('hint').textContent='Select a forecast point'
   $('date').textContent='Soil · 17 Dec 2026 00Z'
   $('flag').textContent='Forecast examples · not live'
   $('src').textContent='NASA SPoRT-LIS · WPC QPF · NDFD · USGS NLDI · RFC guidance'
   el.setAttribute('aria-label','Soil conditions and forecast locations. Select a sample for details.')
   changeExample(0)
 }else if(v)setMetro(metroId||$('metro').value)
 else{
  $('date').textContent=day(Date.parse(meta.valid)/1000)+' · '+meta.valid.slice(11,16)+' UTC'
  $('flag').textContent='Snapshot · not live';reset();update()
 }
}



function zoomBy(f,x=cw/2,y=ch/2){
 const [a,b]=world([x,y])
 zoom=clamp(zoom*f,replay?10:1,replay||scouting?1600:24)
 scale=base()*zoom;center=[a-(x-cw/2)/scale,b-(y-ch/2)/scale]
 $('hover').hidden=true;draw()
}
const mouse=e=>{let box=el.getBoundingClientRect();return [e.clientX-box.left,e.clientY-box.top]}
function hover(x,y,p){
 const h=$('hover'),f=mode(),key=palette[f]
 let v,name
 if(replay){
  const r=locate(p,basins)
  if(r){v=dataset().rows[r.id];name=v.name}
 }else{
  const r=locate(p,counties)
  if(r){name=r.name+', '+r.abbr;v=sample(p)}
 }
 h.hidden=!v
 if(!v)return
 const i=category(f,v)
 h.textContent=name+' · '+(key.breaks.length?fmt(v[f],['slope','signed','qpf','h1','h3','q15'].includes(f)?2:1,' '+key.unit):key.keys[i]||'Unavailable')
 h.style.left=clamp(x+14,2,cw-h.offsetWidth-4)+'px';h.style.top=(y<62?y+18:y-h.offsetHeight-10)+'px'
}
function bind(){
 $('nation').onclick=()=>{if(replay||scouting)enter(false)}
 $('search').onclick=()=>{if(!scouting)enter(false,null,true)}
 $('pfield').onchange=update
 $('example').onchange=()=>changeExample(+$('example').value)
 $('basin').onclick=()=>{if(!replay)enter(true)}
 $('metro').onchange=()=>setMetro($('metro').value)
 $('shift').onchange=()=>{setVerify(false);$('at').value=0;update()}
 $('region').onchange=()=>{reset();pin=presets[$('region').value]?.slice(0,2)||[-122.021,47.585];update()}
 $('field').onchange=$('mode').onchange=update
 $('county').onchange=()=>draw()
 $('at').oninput=update
 for(const [id,step] of [['prev',-5],['next',5]])$(id).onclick=()=>{$('at').value=clamp(+$('at').value+step,0,359);update()}
 $('zin').onclick=()=>zoomBy(1.6);$('zout').onclick=()=>zoomBy(1/1.6)
 $('home').onclick=()=>{reset();draw()};$('save').onclick=save
 $('about').onclick=()=>$('methods').showModal();$('close').onclick=()=>$('methods').close()
 el.addEventListener('wheel',e=>{e.preventDefault();zoomBy(Math.exp(clamp(-e.deltaY*.0016,-.48,.48)),...mouse(e))},{passive:false})
 el.onpointerdown=e=>{
  if(drag||e.button!==0)return
  el.setPointerCapture(e.pointerId)
  drag={id:e.pointerId,pos:mouse(e),center,move:false};$('hover').hidden=true
 }
 el.onpointermove=e=>{
  const [x,y]=mouse(e)
  if(!drag){if(e.pointerType==='mouse')hover(x,y,world([x,y]));return}
  if(e.pointerId!==drag.id)return
  let dx=x-drag.pos[0],dy=y-drag.pos[1]
  if(Math.abs(dx)+Math.abs(dy)>4)drag.move=true
  if(drag.move){center=[drag.center[0]-dx/scale,drag.center[1]-dy/scale];draw()}
 }
 el.onpointerleave=()=>$('hover').hidden=true
 el.onpointercancel=()=>{drag=null}
 el.onpointerup=e=>{
  if(!drag||drag.id!==e.pointerId)return
  let click=!drag.move;drag=null
  if(!click)return
  const q=world(mouse(e))
  if(scouting){
    const [x,y]=mouse(e),d=example().coords.map(ll=>{const [u,v]=screen(project(ll));return Math.hypot(u-x,v-y)})
    if(Math.min(...d)<17){pointShown=d.indexOf(Math.min(...d));update()}
    return
  }
  if(!replay){pin=unproject(q);update();return}
  const r=locate(q,basins)
  if(r)selectSite(r.id)
  else{
   const neighbor=basins.find(r=>Math.hypot(...screen(project(metro().sites[r.id].point)).map((v,i)=>v-mouse(e)[i]))<9)
   if(neighbor)selectSite(neighbor.id)
  }
 }
 new ResizeObserver(()=>{if(el.clientWidth!==cw||el.clientHeight!==ch){fit();reset();draw()}}).observe(el)
}



function save(){
 const p=palette[mode()],matrix=p.breaks.length===0,cols=matrix?3:p.keys.length
 const w=2000,h=Math.round(el.height*w/el.width),a=document.createElement('canvas')
 a.width=w;a.height=120+h+(matrix?298:166)
 const g=a.getContext('2d')
 g.fillStyle='white';g.fillRect(0,0,w,a.height)
 g.fillStyle='#162e44';g.font='bold 44px Arial'
 g.fillText('H9    /    '+p.label+'   ·   '+p.unit,42,55)
 g.font='29px Arial'
 g.fillText($('date').textContent+'     |     '+$('flag').textContent+(scouting?'   |   '+locname(example())+' '+startEnd(example()):'')+(replay?'     |     '+($('metro').value==='stl'?'St. Louis':'Charlotte')+'     |     '+$('clock').textContent+'     |     '+$('available').textContent:''),42,99,w-84)
 g.drawImage(el,0,120,w,h)
 const step=(w-84)/(cols+1)
 ;[...p.keys,'Unavailable'].forEach((k,i)=>{
   const col=i===p.keys.length?cols:i%cols,row=i===p.keys.length?0:Math.floor(i/cols)
   let x=42+step*col,y=140+h+row*66
   g.fillStyle=p.colors[i]||grey;g.fillRect(x,y,step-5,19)
   g.fillStyle='#132d42';g.font='bold 26px Arial';g.fillText(k,x,y+50,step-10)
 })
 g.font='26px Arial';g.fillText('Research only · '+$('src').textContent,42,a.height-52,w-84)
 g.fillText(scouting?'Gold = WPC & NDFD ≥0.40 in with liquid signal. Gray = excluded. Outlines: Wilson & Trask, when shown.':replay?'Archive timing only. Gauge outlets in navy; reports in pink when revealed. Six-hour FFG is an earlier reference.':'0–10 cm shallow · 0–200 cm deep · pp = percentage points. No flash flood probabilities.',42,a.height-18,w-84)
 a.toBlob(b=>{
  const link=document.createElement('a')
  link.download=`H9-${replay?$('metro').value+'-'+shift().key+'-min'+$('at').value:scouting?'Forecast-'+example().county+'-'+$('example').value:'20261217T00Z'}-${mode()}.png`
  link.href=URL.createObjectURL(b);link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1500)
 })
}



let scouting=false,oregon,areas,polyOR,pointShown=4
const example=()=>areas.examples[+$('example').value]
const startEnd=o=>`${day(Date.parse(o.start)/1000)} · ${o.start.slice(11,13)}–${o.end.slice(11,13)}Z`
const locname=o=>esc(o.county)+', '+o.state
function plotStudy(dot,label){
 const o=example()
 if(+$('example').value===0){
   for(const [k,v] of polyOR.entries()){
     ctx.save()
     const [x,y]=screen([0,0])
     ctx.translate(x,y);ctx.scale(scale,scale)
     ctx.strokeStyle='#fff';ctx.lineWidth=4/scale;ctx.stroke(v.p)
     ctx.strokeStyle='#142c43';ctx.lineWidth=2/scale;ctx.stroke(v.p)
     ctx.restore()
     const [dx,dy]=screen(project(oregon.stations[k].point))
     ctx.fillStyle='#0e2133';ctx.fillRect(dx-4,dy-4,8,8);ctx.strokeStyle='white';ctx.lineWidth=1.5;ctx.strokeRect(dx-4,dy-4,8,8)
     if(k===0)label('Gauge', [dx-30,dy+13],12,'#162a44')
     if(zoom>=30)label(k===0?'Wilson R.':'Trask R.',screen(project(k===0?[-123.48,45.567]:[-123.54,45.408])),14,'#12233a')
   }
 }
 o.coords.forEach((q,i)=>{
  const [w,n,l]=o.points[i]
  const hit=w>=.4&&n>=.4&&l
  if(i===pointShown)dot(q,10,'#ffffff','#102c44',2)
  dot(q,6,hit?'#ffb722':'#e7edf2','#152737',1.5)
 })
}
function forecastPanel(){
 const o=example(),pt=o.coords[pointShown],values=sample(project(pt)),[w,n,l]=o.points[pointShown]
 const eligible=w>=.4&&n>=.4&&l
 $('inspect').innerHTML=`<div class="kicker">Six-hour forecast area</div><h3>${locname(o)}</h3><div class="sub">${startEnd(o)} · forecast period</div>
 <section><h4>Median over nine grid points</h4>
 ${tri([['WPC',inch(o.wpc)],['NDFD',inch(o.ndfd)],['Matched',o.hits+'/9']])}
 <p class="sub" style="margin-top:.6rem">Gold: both forecast at least 0.40″ with a liquid signal. Gray: criterion not met or uncertain phase.</p></section>
 <section><h4>Selected point · ${pointShown+1} of 9</h4>
 <p class="sub">${pt[1].toFixed(3)}°N, ${Math.abs(pt[0]).toFixed(3)}°W · ${eligible?'Matched':!l?'Phase not confirmed':'Below criterion'}</p>
 ${row('WPC / NDFD',inch(w)+' / '+inch(n))}</section>
 <section><h4>SPoRT · 17 Dec 00Z</h4>
 ${row('0–10 cm moisture',pc(values.rsm))}
 ${row('24 h · shallow',plus(values.day,1,' pp'))}${row('7 days · deep',plus(values.week,1,' pp'))}</section>
 <div class="note">${+$('example').value===0?'The outlines show the Wilson and Trask drainages. Compare their basin means below.':'The points span a forecast area, not a drainage. Choose Tillamook for the catchment comparison.'}</div>
 <button class="action" id="seeTable">View ${+$('example').value===0?'drainage comparison':'forecast examples'}</button>`
 $('seeTable').onclick=()=>$('review').scrollIntoView({block:'start'})
}



function forecastReview(){
 const selected=+$('example').value
 const a=oregon.stats.map((r,i)=>`<tr><td><a href="https://waterdata.usgs.gov/monitoring-location/USGS-${r.site}/" target="_blank" rel="noopener">${i?'Trask':'Wilson'} River</a></td>
 <td>${oregon.stations[i].area} mi²</td><td>${pc(r.rsm)}</td><td>${plus(r.day,1)} pp</td><td>${plus(r.week,1)} pp</td>
 <td>${inch(r.wpc)}</td><td>${inch(r.ndfd)}</td><td>${inch(r.ffg)}</td><td>${plus(r.wpc_difference,2,'″')}</td><td>${plus(r.ndfd_difference,2,'″')}</td></tr>`).join('')
 const b=areas.examples.map((v,i)=>`<tr class="${selected===i?'selected':''}"><td><button data-ix="${i}">${locname(v)}</button></td><td>${startEnd(v)}</td><td>${inch(v.wpc)}</td><td>${inch(v.ndfd)}</td><td>${v.hits}/9</td></tr>`).join('')
 $('review').innerHTML=`${selected===0?`<h3>Tillamook · upstream drainage averages</h3>
 <p class="explain">Forecast 18 Dec 06–12Z. Soil analysis 17 Dec 00Z. RFC six-hour guidance is from 18 Dec 00Z and ends at 06Z. The subtractions use that earlier reference, not guidance issued for the forecast window.</p>
 <div class="flow"><table><thead><tr>${['Stream','USGS area','Shallow','24 h Δ','Deep 7 d Δ','WPC','NDFD','Earlier FFG','WPC − FFG','NDFD − FFG'].map(k=>`<th>${k}</th>`).join('')}</tr></thead><tbody>${a}</tbody></table></div>
 <p class="sub">Both drainages had complete common coverage. Negative differences do not clear a basin. The black squares mark gauges; no future outcomes have been added.</p><br>`:''}
 <h3>Forecast examples · Pacific Northwest</h3>
 <p class="explain">A nationwide scan found these spatially separated examples in four of five fully checked periods. Six later periods lacked hourly phase data. These rows are not independent storms or an indication of flood likelihood.</p>
 <div class="flow"><table><thead><tr><th>Center</th><th>Six-hour window</th><th>WPC median</th><th>NDFD median</th><th>Matched</th></tr></thead><tbody>${b}</tbody></table></div>
 <p class="sub">Forecasts dated 18 Dec 2026 · WPC 00Z, NDFD 01:30Z. Nine native grid samples spaced about 13 km apart. No live collection or alert.</p>`
 $('review').querySelectorAll('[data-ix]').forEach(btn=>btn.onclick=()=>{changeExample(+btn.dataset.ix);$('frame').scrollIntoView({block:'center'})})
}
function changeExample(i){
 $('example').value=i;pointShown=4
 reset();update()
}



async function init(){
 const get=async name=>{const r=await fetch(name+'.json');if(!r.ok)throw new Error(name);return r.json()}
 const image=new Image(),native=new Image();image.src='soil.png';native.src='native.png'
 let v
 ;[meta,v,cases,areas,oregon]=await Promise.all([get('meta'),get('boundaries'),get('cases'),get('search'),get('oregon'),image.decode(),native.decode()])
 if(image.naturalWidth!==meta.width||image.naturalHeight!==meta.height||meta.valid!=='2026-12-17T00:00:00Z')throw new Error('Wrong raster version')
 shade=document.createElement('canvas');shade.width=meta.width;shade.height=meta.height
 const g=shade.getContext('2d');g.drawImage(image,0,0)
 rgb=g.getImageData(0,0,meta.width,meta.height).data
 for(let ch=0;ch<3;ch++){
  let count=0;for(let i=ch;i<rgb.length;i+=4)count+=rgb[i]!==255
  if(count!==meta.channels[ch].displayed)throw new Error('Raster data mismatch')
 }
 if(native.naturalWidth!==1929||native.naturalHeight!==929)throw new Error('Wrong source grid')
 const src=document.createElement('canvas');src.width=1929;src.height=929
 const i=src.getContext('2d');i.drawImage(native,0,0)
 sourcePixels=i.getImageData(0,0,1929,929).data
 states=v.states.map(([abbr,t,geom])=>vector(t,geom,{abbr}))
 counties=v.counties.map(([abbr,name,t,geom])=>vector(t,geom,{name,abbr}))
 rivers=v.rivers.map(([name,t,geom])=>vector(t,geom,{name}))
 border=new Path2D();for(const r of states)border.addPath(r.p)
 polyOR=oregon.stations.map(r=>vector(r.geometry.type,r.geometry.coordinates,{id:r.site}))
 $('example').innerHTML=areas.examples.map((o,i)=>`<option value="${i}">${locname(o)} · ${o.start.slice(8,10)} Dec ${o.start.slice(11,13)}–${o.end.slice(11,13)}Z</option>`).join('')
 $('notes').innerHTML=`
 <p><b>Keep the dates separate.</b> The national snapshot shows modeled antecedent moisture at 00 UTC on 17 December 2026. The replays use only the historical fields for those storms. The forecast cases pair the December soil snapshot with later forecast windows (18–19 December). This is not a live warning tool.</p>
 <p><b>National map.</b> NASA SPoRT-LIS 0–10 cm relative soil moisture, its 24-hour change, and the native 7-day 0–200 cm change. Point values use the original grid, before the map projection. Display values are rounded to 0.5 points for inspection. The state and county lines are for orientation. Gray includes missing cells and some water areas. Bins include the lower bound; wetting starts at +1 point and drying is below −1 point in the paired view. These are display choices, not impact thresholds.</p>
 <p><b>Forecast cases.</b> Use the same five or more points out of nine including the center, WPC and NDFD each at least 0.40 inches, an hourly rain signal with no wintry or unknown code, and zero forecast snow and ice accumulation. Nine points span about 25 km. Thin the results by about 150 km per window. These forecasts can share inputs. They are a case search, not a probability or independent confirmation. The two basin means use their upstream polygons, separately from the nine-point screen.</p>\n <p><b>Storm selection.</b> Six rain-selected shifts in each metro, ten USGS drainages per metro. The soil field is NWM saturation in the two upper layers (0–40 cm) valid two hours before the shift. It differs from SPoRT RSM. Built cover is 2019 NLCD imperviousness. Terrain is a basin average of the static 0.01° MERIT slope grid. No composite score is assigned.</p>
 <p><b>Forecast comparison.</b> The HRRR run starts three hours before the shift. Subtract six-hour RFC guidance with an internal reference six hours before the shift, requiring 90% shared basin area. That earlier field is a historical comparator, not proof of in-office availability or current guidance. An uncovered basin is unknown.</p>
 <p><b>Replay clock.</b> Drag to a minute in the shift. MRMS radar-only depths use adjacent 15-minute periods, restricted by archive timestamps. The newest must be at most 22 minutes old. Maxima are the largest 15-minute depth in the stated window. Archive time is not workstation receipt time.</p>
 <p><b>Reveal verification.</b> View later MRMS MultiSensor Pass 2 rain, approved USGS peak discharge change relative to the prior three-hour median per square mile, and matched NWS flash flood reports. The response window extends six hours beyond the shift. Reports can arrive later and be outside a given basin. A stream rise does not establish an impact.</p>
 <p>Map references: Census county outlines via Plotly, Natural Earth rivers. <a href="https://github.com/andreworrison-cloud/wpc-hydro-dashboard/tree/research/h9-forecast-surplus-20261210/review/h9-20261210/atlas" rel="noopener" target="_blank">Research files and checks</a>.</p>`
 ready=true;enter(false);bind()
}
init().catch(e=>{
 $('problem').textContent='Map data could not be checked. Reload this research snapshot. '+e.message
 $('problem').hidden=false
})


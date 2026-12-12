/* Experimental, historical H4. Raster images load on selection only. */
window.createH4 = function createH4({map,onChange=()=>{},data=window.H4_CASE,embedded=null}) {
  const modes={soil:'Soil burn severity',NBR:'Burn ratio · NBR',NDVI:'Greenness · NDVI',NDMI:'Moisture index · NDMI',NBR2:'Burn ratio 2 · NBR2'};
  const fires={cam:data,east:window.H4_EAST,grizzly:window.H4_GRIZZLY};
  let fire='cam',pairs=data.dates, bounds=L.latLngBounds(data.bounds);
  const available=()=>fire==='cam'?modes:{soil:modes.soil,NBR:modes.NBR};
  for(const [key,v] of Object.entries(fires)){
    const expected=key==='cam'?Object.keys(modes).slice(1):['NBR'];
    const keys=['soil',...expected.flatMap(m=>Object.keys(v?.dates||{}).map(d=>m+d))];
    if(!v?.zones?.all?.count || !v.dates?.diff || v.scale?.length!==201 ||
       v.scale.join()!==data.scale.join() || !v.bounds || !v.w || !v.h ||
       keys.some(k=>v.assets?.[k]?.path!==v.prefix+k+'.png' || !/^[0-9a-f]{64}$/.test(v.assets[k].sha)))
      throw Error('Check H4 catalog: '+key);
  }
  const names=['Outside mapped area','Unburned / very low','Low','Moderate','High'];
  const pane='h4Fire', layer=L.layerGroup();
  Object.assign((map.getPane(pane)||map.createPane(pane)).style,{zIndex:'348',pointerEvents:'none'});
  const entry={id:'h4-fire',label:'Burn severity & satellite change',kind:'raster',layer,
     description:'Colorado · Three 2020 fires · Historical only',
     keywords:'Cameron Peak East Troublesome Grizzly Creek USFS Sentinel-2 BAER soil HLS NBR NDVI NDMI NBR2 wildfire burn scar satellite change Black Hollow Bennett Creek Dry Creek Colorado'};
  const code=hex=>parseInt(hex.slice(1),16);
  const lut=new Map(data.scale.map((c,i)=>[code(c),i-100]));
  const fmt=v=>(v>0?'+':'')+v.toFixed(3).replace('-','−');
  const enabled=()=>map.hasLayer(layer);
  let mode='soil', pair='22', zone='all', box, image, outline, gen=0, job, url, state='off', pin;
  layer.options.opacity=.91;
  layer.setOpacity=v=>{layer.options.opacity=v;image?.setOpacity(v);return layer;};
  const key=()=>mode==='soil'?'soil':mode+pair;
  const pct=(x,y)=>(100*x/y).toFixed(1)+'%';
  function describe(){
    const s=data.zones[zone], c=s.counts, sum=c.reduce((a,b)=>a+b);
    if(mode==='soil') return '<b>'+pct(c[3]+c[4],sum-c[0])+'</b> of mapped area moderate or high'+(zone==='all'?'':'<br>'+pct(sum-c[0],sum)+' of drainage mapped');
    return 'Median Δ'+mode+' <b>'+fmt(s.med[key()])+'</b><br>'+s.count.toLocaleString('en-US')+' pixels · '+pct(s.count,s.total)+(zone==='all'?' of study area':' of drainage');
  }
  function refresh(){
    if(box){
      box.hidden=!enabled();
      box.querySelector('[data-area]').hidden=Object.keys(data.zones).length===1;
      box.querySelector('[data-pair]').hidden=mode==='soil';
      box.querySelector('[data-info]').innerHTML=state==='ok'?describe():state==='error'?'Map unavailable. Retry or select another map.':'Loading map…';
      box.querySelector('[data-retry]').hidden=state!=='error';
    }
    onChange();
  }
  function legendHTML(){
    if(!enabled())return '';
    const soil=mode==='soil';
    let html='<div class="h4-legend"><small>'+data.name.toUpperCase()+' · HISTORICAL</small><strong>'+(soil?'Soil burn severity':'Δ'+mode+' · satellite change')+'</strong>';
    if(state!=='ok') return html+(state==='error'?'Map unavailable':'Loading map…')+'</div>';
    if(soil) {
      html+='<div>'+data.archive+'</div><div class="h4-classes">'+names.slice(1).map((s,i)=>'<span><i style="background:'+data.colors[i+1]+'"></i>'+s+'</span>').join('')+'</div>';
    } else {
      html+='<div>'+pairs[pair]+'</div><div class="h4-bar" style="background:linear-gradient(90deg,'+data.stops.join(',')+')"></div><div class="h4-axis"><span>≤−1</span><span>−0.5</span><span>0</span><span>+0.5</span><span>≥+1</span></div><div class="h4-axis"><span>Lower '+mode+'</span><span>Higher '+mode+'</span></div><div><i style="background:'+data.missing+'"></i>No shared sample · '+data.sat+'</div>';
    }
    return html+'<footer>'+(soil?'Preliminary · transparent outside mapped classes.':'Later minus earlier · unitless.<br>Gray = missing on at least one date.')+'<br>Context only · no flood rating</footer></div>';
  }
  function clearPin(){if(pin)map.removeLayer(pin);pin=null;}
  function clearRaster(){
    ++gen;job?.abort();job=null;clearPin();
    if(image)layer.removeLayer(image);image=null;
    if(url)URL.revokeObjectURL(url);url=null;
  }
  function drawOutline(){
    if(outline)layer.removeLayer(outline);outline=null;
    if(!enabled()||zone==='all')return;
    const geom=data.zones[zone].boundary;
    outline=L.layerGroup(['#ffffff','#102938'].map((color,i)=>L.geoJSON(geom,{interactive:false,style:{fill:false,color,weight:i?2:5,opacity:.96}})));
    layer.addLayer(outline);
  }
  function fit(){
    const width=map.getSize().x,aside=document.querySelector('body.sidebar-open .dashboard-sidebar');
    const panel=aside?aside.getBoundingClientRect().width:0;
    const left=panel<width*.55?panel:0;
    const target=outline?outline.getLayers()[0].getBounds():bounds;
    map.fitBounds(target,{maxZoom:15,paddingTopLeft:[left+25,85],paddingBottomRight:[width>1300&&document.querySelector('#legend-dock:not(.is-collapsed)')?345:25,65],animate:false});
  }
  async function load(){
    clearRaster();
    if(!enabled())return;
    const ticket=gen,k=key(),asset=data.assets[k], ctl=new AbortController();
    job=ctl;state='loading';refresh();
    const timeout=setTimeout(()=>ctl.abort(),20000);
    try {
      if(asset?.path!==data.prefix+k+'.png')throw Error('Wrong asset');
      const r=await fetch(embedded?embedded[data.prefix+k]:new URL('h4/'+asset.path+'?v='+asset.sha.slice(0,12),document.baseURI),{signal:ctl.signal});
      if(!r.ok)throw Error('Map request failed');
      const bytes=await r.arrayBuffer();
      const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
      if(hash!==asset.sha)throw Error('Map integrity check failed');
      if(ticket!==gen||!enabled())return;
      url=URL.createObjectURL(new Blob([bytes],{type:'image/png'}));
      const img=new Image(); img.src=url;await img.decode();
      if(ticket!==gen||!enabled())return;
      if(img.width!==data.w||img.height!==data.h)throw Error('Map dimensions do not match');
      image=L.imageOverlay(img,bounds,{pane,opacity:layer.options.opacity,className:'h4-img',interactive:false});
      layer.addLayer(image);state='ok';
    } catch(e){
      if(ticket!==gen||!enabled())return;
      clearRaster();state='error';console.warn('H4:',e.message);
    } finally{clearTimeout(timeout);}
    refresh();
  }
  function inspect(e){
    clearPin();
    if(!image||state!=='ok'||!bounds.contains(e.latlng))return;
    const pt=map.options.crs.project(e.latlng), nw=map.options.crs.project(bounds.getNorthWest()),se=map.options.crs.project(bounds.getSouthEast());
    const x=Math.floor((pt.x-nw.x)/(se.x-nw.x)*data.w),y=Math.floor((pt.y-nw.y)/(se.y-nw.y)*data.h);
    if(x<0||x>=data.w||y<0||y>=data.h)return;
    const canvas=document.createElement('canvas');canvas.width=canvas.height=1;
    const ctx=canvas.getContext('2d');ctx.drawImage(image.getElement(),x,y,1,1,0,0,1,1);
    const [r,g,b,a]=ctx.getImageData(0,0,1,1).data;
    if(!a)return;
    const color=r*65536+g*256+b, val=lut.get(color);
    const display=mode==='soil'?names[data.colors.map(code).indexOf(color)]:val==null?'No common sample':('Δ'+mode+' '+(val===-100?'≤':val===100?'≥':'≈ ')+(val>0?'+':'')+(val/100).toFixed(2));
    const content=document.createElement('span');content.className='h4-tip';
    content.innerHTML='<strong>'+display+'</strong><br>'+(mode==='soil'?data.archive:pairs[pair])+'<br>'+e.latlng.lat.toFixed(4)+'° N · '+(-e.latlng.lng).toFixed(4)+'° W';
    pin=L.tooltip({permanent:true,direction:'top',opacity:1,offset:[0,-5]}).setLatLng(e.latlng).setContent(content).addTo(map);
  }
  layer.on('add',()=>{map.on('click',inspect);drawOutline();if(map.getZoom()<8||!map.getBounds().intersects(bounds))fit();load();});
  layer.on('remove',()=>{map.off('click',inspect);clearRaster();drawOutline();state='off';refresh();});
  function mount(parent){
    box=document.createElement('div');box.className='h4-tools';box.hidden=!enabled();
    const options=(list)=>Object.entries(list).map(([k,s])=>'<option value="'+k+'">'+s+'</option>').join('');
    const fireNames=Object.fromEntries(Object.entries(fires).map(([k,v])=>[k,v.name]));
    const areas=()=>Object.fromEntries(Object.entries(data.zones).map(([k,z])=>[k,z.name]));
    box.innerHTML='<label>Fire<select data-h4="fire">'+options(fireNames)+'</select></label>'+
      '<label>Map<select data-h4="mode">'+options(available())+'</select></label>'+
      '<label data-pair>Observation − reference<select data-h4="pair">'+options(pairs)+'</select></label>'+
      '<label data-area>Area<select data-h4="zone">'+options(areas())+'</select></label>'+
      '<button type="button" data-fit>Zoom to area</button><div role="status" data-info></div><button type="button" data-retry hidden>Retry map</button>';
    const control=(key,val,act)=>{const el=box.querySelector('[data-h4="'+key+'"]');el.value=val;el.onchange=()=>act(el.value);};
    control('fire',fire,v=>{
      if(!Object.hasOwn(fires,v)||v===fire)return;
      fire=v;data=fires[v];pairs=data.dates;bounds=L.latLngBounds(data.bounds);
      zone='all';pair=fire==='east'?'23':'22';
      if(!Object.hasOwn(available(),mode))mode='NBR';
      for(const [key,list,choice] of [['mode',available(),mode],['pair',pairs,pair],['zone',areas(),zone]]){
        const el=box.querySelector('[data-h4="'+key+'"]');
        el.innerHTML=options(list);el.value=choice;
      }
      drawOutline();fit();load();
    });
    control('mode',mode,v=>{mode=v;load();});
    control('pair',pair,v=>{pair=v;load();});
    control('zone',zone,v=>{zone=v;clearPin();drawOutline();fit();refresh();});
    box.querySelector('[data-fit]').onclick=fit;
    box.querySelector('[data-retry]').onclick=load;
    parent.append(box);
    box.querySelector('[data-pair]').hidden=mode==='soil';
    if(enabled())refresh();
  }
  return {entry,mount,legendHTML,fit,getCase:()=>data};
};

from pathlib import Path
import gzip,base64
P=Path(__file__).resolve().parent;O=P/'publish';s=(P.parent/'next/publish/template.html').read_text()
def rep(a,b):
 global s
 assert a in s,a[:150];s=s.replace(a,b)
rep('Landscape sensitivity & rainfall forcing','H9 · Landscape sensitivity & emerging rainfall')
rep('Interrogate the same watersheds on two synchronized maps · HRRR and RRFS comparison.','Four evidence streams · historical landscape, postfire sensitivity, rainfall forcing and observed response.')
rep('HISTORICAL RESEARCH · NOT ALERT GUIDANCE','ARCHIVED RESEARCH · NO ALERT GUIDANCE')
rep('<option value="small">0.5–&lt;5 mi²</option>','<option value="small">0.5–&lt;5 mi²</option><option value="fire">Postfire assessment / study basins</option>')
rep('<option value="prior">Preceding 6h MRMS Pass 2</option>','<option value="prior">Preceding 6h MRMS Pass 2</option><option value="sbs">BAER moderate + high severity</option><option value="scenario">USGS historical scenario category</option><option value="i15">Historical 15m I50 (secondary)</option><option value="i30">Historical 30m I50 (secondary)</option>')
rep('<p>Individual ground fields; circles show recent basin-average radar rain.</p>','<p>Independent landscape and historical postfire references; circles show recent basin-average radar.</p>')
rep('Gray hatching = unknown. No verified burn-basin assignment for the December cases.','Gray hatching = unknown or withheld. Historical soil burn severity is field validated; no inference of current recovery.')
rep('Selected drainage · ground & recent rain','Selected drainage · landscape & postfire sensitivity')
rep('<div class="sources" id="postfire"></div>','<div class="sources" id="postfire"></div><div id="firepanel" class="hide"><h3>Historical postfire assessment</h3><div id="firemetrics" class="metrics"></div><div id="firemeta" class="sources"></div></div>')
rep('<div class="sources" id="gauges"></div>','<div class="sources" id="gauges"></div><div id="gaugepanel" class="hide"><h3>Independent point-gauge comparison</h3><div class="metrics" id="gaugemetrics"></div><div class="sources" id="gaugeinfo"></div><svg id="gaugeplot" class="plot" viewBox="0 0 600 150" role="img" aria-label="Matched radar and gauge intervals"></svg></div><div id="studypanel" class="hide"><h3>Measured storm sediment</h3><div class="metrics" id="studymetrics"></div><div class="sources" id="studymeta"></div></div>')
rep('Compare monitored drainages','Compare selected drainage cohort')
rep('Burn severity and basin-specific debris-flow reference evidence are being evaluated independently; no burn status is assigned to these drainages without a verified spatial match.','BAER soil burn severity (USDA Forest Service), USGS historical postfire assessments, secondary Eaton numerical thresholds, California DWR CDEC, and Geyman et al. measured sediment. No hydrologic recovery or forecast skill inferred; missing evidence stays unknown.')
rep("function gval(s,b,key){if(!b)return null;if(key==='soil')return b.soil;if(key==='imperv'||key==='slope')return s[key];",'''G.sbs={title:'Historical BAER moderate + high (% of basin)',cuts:[10,25,50,75,90],colors:['#f4f2d9','#e1d9a5','#edba6b','#e58140','#b94731','#762739']};
G.scenario={title:'Historical USGS conditional probability category (%)',cuts:[20,40,60,80],colors:['#e5eadc','#dcdf8d','#f2bb5d','#e28538','#ae3c32']};
G.i15={title:'Secondary historical 15m I50 (mm/h)',cuts:[16,20,30,40,60],colors:['#5e2e76','#8c55a0','#c389ad','#efb87d','#e0df8b','#95c8b4']};
G.i30={title:'Secondary historical 30m I50 (mm/h)',cuts:[12,16,20,30,40],colors:G.i15.colors};
function fireVisible(s){return !!s?.fire&&(mode==='review'||(s.sbsMeta?.published&&t(s.sbsMeta.published+'T23:59:59Z')<=time()))}
function refVisible(s){return !!s?.scenario&&(mode==='review'||(s.assessment&&t(s.assessment)<=time()&&t('2025-01-28T23:59:59Z')<=time()&&C.start.startsWith('2026')))}
function gval(s,b,key){if(!b)return null;if(key==='soil')return b.soil;if(key==='imperv'||key==='slope')return s[key]??null;if(key==='sbs')return fireVisible(s)?s.sbs??null:null;if(key==='scenario')return refVisible(s)?Number(s.scenario.split('-')[0]):null;if(key==='i15'||key==='i30')return refVisible(s)?s[key]??null:null;''')
# map points and outlines: selected site drawn last, not mask forecast
rep("for(let s of sites){let b=C.basins[s.id],v=gval", "for(let s of [...sites].sort((a,b)=>(a.id===sid)-(b.id===sid))){let b=C.basins[s.id],v=gval")
rep("if(mode==='review'&&right){for(let r",'''if(mode==='review'&&!right){let st=new Map((C.postGauges||[]).map(g=>[g.station,g]));for(let g of st.values()){let [x,y]=point([g.lon,g.lat]);let z=node('path',{d:'M'+x+','+(y-9)+' l8,9 -8,9 -8,-9 z',fill:'#17a0a2',stroke:'#143d52','stroke-width':2,tabindex:0,role:'button','aria-label':g.station+' postfire gauge',class:'geo'},m);node('title',{},z).textContent=g.station+' · exact archived gauge intervals';act(z,g.site)}}
 if(mode==='review'&&right){for(let r''')
rep("let choose=R.sites.some(s=>s.cohort===$('cohort').value)?$('cohort').value:R.sites.some(s=>s.cohort==='large')?'large':'small';", "let choose=R.postfire?'fire':R.sites.some(s=>s.cohort===$('cohort').value)?$('cohort').value:R.sites.some(s=>s.cohort==='large')?'large':'small';")
rep("sid=null;setCohort();minute=0;mode='replay';", "sid=null;setCohort();if(C.postGauges?.length&&sites.some(s=>s.id===C.postGauges[0].site))sid=C.postGauges[0].site;if(R.study&&sites.some(s=>s.id==='DB-4'))sid='DB-4';minute=0;mode='replay';")
rep("$('ground').value=C.city==='la'?'slope':C.city==='atl'?'imperv':$('ground').value;", "$('ground').value=R.postfire?'sbs':C.city==='la'?'slope':C.city==='atl'?'imperv':'soil';")
rep("function render(){if(!C)return;modeField();", "function render(){if(!C)return;modeField();")
# clear and rebuild postfire details during all renders
rep("function table(){let paired=",'''function fireDetails(){let s=sites.find(s=>s.id===sid),b=s?C.basins[sid]:null;let fire=!!s?.fire,review=mode==='review',show=fire&&fireVisible(s),refs=fire&&refVisible(s);$('firepanel').classList.toggle('hide',!fire);$('firemetrics').innerHTML='';$('firemeta').textContent='';$('gaugepanel').classList.toggle('hide',true);$('gaugemetrics').innerHTML='';$('gaugeinfo').textContent='';$('gaugeplot').replaceChildren();$('studypanel').classList.toggle('hide',true);$('studymetrics').innerHTML='';$('studymeta').textContent='';
 if(fire){let n=+$('rain').value,d=n*15,q=rain(b,n),i=d===15?s.i15:d===30?s.i30:null,valid=refs&&i!=null&&q.v!==null;let rate=q.v===null?null:q.v*25.4*60/d;
 $('firemetrics').innerHTML=[metric('BAER moderate + high',show?s.sbs:null,'%',show?fmt(s.sbsCoverage,1)+'% assessed area':'Published after desk clock',1),metric('15m I50',refs?s.i15:null,'mm/h','Secondary historical reference',1),metric('30m I50',refs?s.i30:null,'mm/h','Secondary historical reference',1),metric('Radar / I50',valid?rate/i:null,'×',d<=30?rainnames[n]+' basin mean; not real-time probability':'Select 15 or 30 minutes',2)].join('');
 $('firemeta').textContent='BAER imagery '+s.sbsMeta.image+' · publication '+s.sbsMeta.published+' · '+s.sbsMeta.resolution+' m. '+(show?'Class fractions (% entire drainage): '+s.sbsFractions.map((v,j)=>['very low','low','moderate','high'][j]+' '+fmt(v,1)).join(' · '):'Severity withheld at replay clock.')+' '+(refs?'USGS v'+s.version+' historical '+s.scenarioRate+' mm/h scenario: '+s.scenario+'. Numerical I50 secondary only.':'No historical scenario or I50 available at this clock / geometry.')+' '+fmt(b.effectiveCells,2)+' effective MRMS cells; small basins may have only one cell. No recovery inference.';
 let gg=(C.postGauges||[]).filter(v=>v.site===sid&&v.duration===d);
 if(review&&gg.length){$('gaugepanel').classList.toggle('hide',false);let pairs=gg.filter(v=>v.gauge!==null),latestPair=gg.find(v=>t(v.end)===time())||null,pk=pairs.reduce((a,v)=>!a||v.gauge>a.gauge?v:a,null);$('gaugemetrics').innerHTML=[metric('Selected end gauge',latestPair?.gauge,'in','Exact time; no interpolation'),metric('Same radar cell',latestPair?.radar,'in','Point sample'),metric('Matched peak gauge',pk?.gauge,'in',pk?utc(pk.end):'No valid pairs'),metric('Radar at gauge peak',pk?.radar,'in',pairs.length+'/'+gg.length+' exact gauge pairs'),metric('Gauge peak / I50',pk&&i!=null?pk.gauge*25.4*60/d/i:null,'×','Historical reference; point only')].join('');$('gaugeinfo').textContent=gg[0].station+' · CDEC archive, approval and receipt unavailable. Peak uses full shift later evidence; selected end must be exact. Blank intervals remain missing. Gauge intensity never substitutes for basin mean or suppresses ground.';
 let m=$('gaugeplot'),mx=Math.max(.1,...gg.map(v=>Math.max(v.gauge??0,v.radar??0)));for(let k=0;k<=2;k++){let y=110-k*40;node('line',{x1:38,x2:585,y1:y,y2:y,stroke:'#d7e3e7'},m);node('text',{x:33,y:y+3,'text-anchor':'end','font-size':10},m).textContent=fmt(mx*k/2)}for(let v of gg){let x=38+(t(v.end)-t(C.start))/21600000*542;if(v.radar!==null)node('rect',{x:x-8,y:110-v.radar/mx*80,width:14,height:Math.max(1,v.radar/mx*80),fill:'#7baac4'},m);if(v.gauge!==null)node('circle',{cx:x,cy:110-v.gauge/mx*80,r:4.5,fill:'#c04e32',stroke:'white'},m)}node('line',{x1:38+minute/360*542,x2:38+minute/360*542,y1:18,y2:113,stroke:'#087880','stroke-dasharray':'4 3'},m);node('text',{x:38,y:140,'font-size':11,fill:'#536c77'},m).textContent='Blue bars: radar · red dots: gauge · +0 to +6 h';
 }
 if(s.study&&review){$('studypanel').classList.toggle('hide',false);let feb=C.id.includes('20250213');$('studymetrics').innerHTML=[metric('Measured storm sediment',feb?s.volume:null,'m³','Reported volume · full storm',0),metric('Reported uncertainty',feb?s.volumeUncertainty:null,'m³','Study uncertainty',0),metric('Component discrepancy',feb?s.discrepancy:null,'m³','Reported minus component sum',0)].join('');$('studymeta').textContent='Modified study watershed · components '+s.studySegments.join(', ')+'. '+(feb?'Independent February 13 storm-integrated outcome; not assigned to precise six-hour rain block.':'January comparison: Bailey minor storm, no sediment label for all catchments.')+' No I50 transferred to grouped or altered polygons.'}
 }}
function table(){let paired=''')
rep("details();table()}","details();fireDetails();table()}")
rep("let gg=C.gauges||[],group={};","let gg=C.gauges||[],group={};")
# improve selected USGS response show baseline/peak in later only.
rep("if(b.flow?.mixedRise!==undefined)", "if(b.flow?.baseline!==undefined)a.push(metric('Start discharge',b.flow.baseline,'cfs','Provisional',0),metric('Shift peak',b.flow.shiftPeak,'cfs','Provisional',0),metric('Following 6h peak',b.flow.nextPeak,'cfs','Later provisional',0));if(b.flow?.mixedRise!==undefined)")
# case-specific disclaimer and legend marker; historical replay static source caveat
rep('late FFG is nominal, and Atlanta alone retains earlier source receipt.', 'late FFG is nominal; historical gauge and sediment records are retrospective.')
rep('No probability, single H9 score or alert thresholds.', 'Static layers are retrospective context; historical BAER and scenario dates are gated. No single H9 score or alert thresholds.')
rep('No monitored drainage meets this scale screen in this region.', 'No drainage meets this cohort screen in this region.')
rep('No eligible monitored drainage','No eligible drainage')
rep('No monitored basin-level ground estimate','No basin-level ground estimate')
rep("if(mode==='review'&&right){for(let r of C.reports||[]){if(r.phase!=='evaluation')continue;", "if(mode==='review'&&right){for(let r of C.reports||[]){if(r.phase!=='evaluation'||+r.lon<R.box[0]||+r.lon>R.box[2]||+r.lat<R.box[1]||+r.lat>R.box[3])continue;")
rep("+'<span><i class=\"chip hatch\"></i>Unknown</span>'", "+'<span><i class=\"chip hatch\"></i>Unknown / withheld</span>'")
rep('Historical severity and spectral change alone do not establish hydrologic recovery.','Historical severity and spectral change do not establish hydrologic recovery.')
# adapt mobile and metric sizing
rep('.metric b{display:block;font:700 21px/1.25', '.metric b{display:block;font:700 17px/1.25')
rep('No supported basin forecast calculation in this view.', 'No supported basin forecast calculation in this view; lack of coverage is not zero rainfall.')
(O/'template.html').write_text(s)
(O/'H9-Unified-Research-Desk.html').write_text(s.replace('__PAYLOAD__',base64.b64encode(gzip.compress((O/'data.json').read_bytes(),mtime=0,compresslevel=9)).decode()))

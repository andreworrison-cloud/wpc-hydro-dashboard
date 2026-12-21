// Execute the actual embedded script in a minimal DOM harness, including the
// compressed payload; check state and display behavior without an external browser.
// This is a logic test, not a pixel/layout or real-input browser test.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const dir=path.dirname(fileURLToPath(import.meta.url));
const html=fs.readFileSync(path.join(dir,'H9-Paired-Model-Desk.html'),'utf8');
class El{
 constructor(tag='div'){this.tag=tag;this.children=[];this.attrs={};this.events={};this.hidden=false;this.textContent='';this._html='';this.value='';this.classList={toggle:(k,v)=>{this[k]=v}}}
 setAttribute(k,v){this.attrs[k]=String(v)}
 append(e){this.children.push(e);if(this.tag==='select'&&!this.value)this.value=e.value;}
 replaceChildren(){this.children=[];this._html='';this.textContent=''}
 addEventListener(k,f){this.events[k]=f}
 get innerHTML(){return this._html}
 set innerHTML(s){this._html=s;this.children=[]}
 querySelectorAll(sel){if(sel==='tr')return [...this._html.matchAll(/<tr data-id="([^"]+)"/g)].map(m=>{const z=new El('tr');z.dataset={id:m[1]};return z});return []}
}
const els={};for(const m of html.matchAll(/<([a-z][a-z0-9]*)\b[^>]*\bid="([^"]+)"/g))els[m[2]]=new El(m[1]);els.payload.textContent=html.match(/<script id="payload"[^>]*>([^<]+)<\/script>/)[1];els.model.value='hrrr';els.ground.value='soil';els.rain.value='1';els.cohort.value='large';els.field.value='qpf';els.duration.value='6';
const context=vm.createContext({console,atob,Blob,DecompressionStream,Response,Uint8Array,setTimeout,document:{getElementById:x=>els[x],createElement:t=>new El(t),createElementNS:(n,t)=>new El(t)},window:{addEventListener(){}}});
const source=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];await vm.runInContext(source.replace(/init\(\);\s*$/,'init()'),context);const js=x=>vm.runInContext(x,context);
assert.equal(els.loading.hidden,true,els.loading.textContent);
assert.equal(js('D.cases.length'),39);assert.equal(js('Object.keys(D.regions).length'),12);assert.equal(js('Object.values(D.regions).reduce((n,r)=>n+r.sites.length,0)'),125);
js("switchCase('kc-071706')");assert.equal(js('fstate().valid'),true);
assert.equal(els.later.hide,true);
const countLeft=()=>els.left.children.filter(x=>x.tag==='path'&&x.attrs.class==='geo').length;
let n=countLeft();assert(n>0);
els.field.value='surplus';js('render()');assert.equal(js('fstate().valid'),false);assert.equal(countLeft(),n);assert.doesNotMatch(els.forecastmetrics.innerHTML,/Signed surplus/);
js("mode='review';render()");assert.equal(js('fstate().valid'),true);assert.equal(countLeft(),n);assert.match(els.forecastmetrics.innerHTML,/Signed surplus/);
js("select('USGS-06914990')");assert.match(els.forecastmetrics.innerHTML,/-2\.73/);
js("mode='replay';render()");assert.equal(els.outcome.innerHTML,'');assert.equal(els.later.hide,true);assert.doesNotMatch(els.forecastmetrics.innerHTML,/Signed surplus/);
els.field.value='pass2';js('render()');assert.equal(js('fstate().valid'),false);
let cases=js('D.cases.map(c=>[c.id,c.city,Object.keys(c.basins).length])');
for(const [id,city,n]of cases){js('switchCase('+JSON.stringify(id)+')');assert.equal(js('Object.keys(C.basins).length'),n);assert.equal(els.region.value,city);assert.equal(els.event.value,id);assert.equal(els.later.hide,true);for(const duration of ['1','3','6']){els.duration.value=duration;js('windows();render()');assert.equal(els.window.children.length,7-Number(duration));for(let end=Number(duration);end<=6;end++){els.window.value=String(end);js('render()');if(js('!!C.forecastGroup'))assert.equal(js('fwin().duration'),Number(duration));}}}
js("switchCase('cin-20260717')");els.cohort.value='small';js('setCohort();render()');assert.equal(js('sites.length'),3);assert.equal(js("rain(C.basins[sid],12).v"),null);js('setTime(60)');assert(js("rain(C.basins[sid],12).v!==null"));assert(js("rain(C.basins[sid],4).v!==null"));
js("switchCase('zio-20260831')");assert.equal(js('sites.length'),0);assert.match(els.station.textContent,/No eligible/);js("mode='review';render()");assert.match(els.outcome.innerHTML,/5920/);
js("switchCase('tpa-071418')");els.cohort.value='large';js("setCohort();select('USGS-02294330')");assert.equal(js("gval(sites.find(s=>s.id===sid),C.basins[sid],'soil')"),null);
js("switchCase('kc-071706');zoom(1.35)");assert.equal(js('view.z'),1.35);js('fit()');assert.equal(js('view.z'),1);
// Legacy test.
console.log('PASS: embedded JS, 39 shifts, 12 regions, 125 sites, all 429 duration/case combinations, archive clock gates, negative surplus never hides ground, empty Zion cohort, missing soil, review isolation, synchronized view.');

const paired=['la-20261201','atl-20261204','pit-20260904','zio-20260831'];let tested=0;for(const id of js('D.cases.map(c=>c.id)')){js('switchCase('+JSON.stringify(id)+')');let left=countLeft();els.model.value='rrfs';js('render()');assert.equal(js('!!fwin()'),paired.includes(id));if(!paired.includes(id)){assert.equal(js('fstate().valid'),false);assert.match(els.rightnote.textContent,/RRFS unavailable/);}else{for(const model of ['hrrr','rrfs','paired']){els.model.value=model;els.field.value=model==='paired'?'delta':'qpf';for(const d of ['1','3','6']){els.duration.value=d;js('windows();render()');for(let end=+d;end<=6;end++){els.window.value=String(end);js('render()');assert.equal(js('fwin().duration'),+d);assert.equal(js('fstate().valid'),true);assert.equal(countLeft(),left);tested++;}}els.field.value=model==='paired'?'agreement':'surplus';js('render()');assert.equal(js('fstate().valid'),false);assert.equal(els.later.hide,true);js("mode='review';render()");assert.equal(js('fstate().valid'),true);assert.equal(countLeft(),left);js("mode='replay';render()");assert.equal(js('fstate().valid'),false);}}assert.equal(countLeft(),left);}js("switchCase('la-20261201');select('USGS-11098000');mode='review';render()");assert.match(els.outcome.innerHTML,/Provisional 60m rise/);assert.equal(js("gval(sites.find(s=>s.id===sid),C.basins[sid],'soil')"),null);assert(js("gval(sites.find(s=>s.id===sid),C.basins[sid],'slope')")>0);console.log('PASS:',tested,'actual JS paired windows; no substitute model; guidance and outcomes gated; ground remains visible; new slope and provisional data.');

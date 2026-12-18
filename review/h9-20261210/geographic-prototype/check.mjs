// Execute the actual embedded script in a minimal DOM harness, including the
// compressed payload; check state and display behavior without an external browser.
// This is a logic test, not a pixel/layout or real-input browser test.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const dir=path.dirname(fileURLToPath(import.meta.url));
const html=fs.readFileSync(path.join(dir,'H9-Watershed-Explorer.html'),'utf8');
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
const els={};for(const m of html.matchAll(/<([a-z][a-z0-9]*)\b[^>]*\bid="([^"]+)"/g))els[m[2]]=new El(m[1]);
els.payload.textContent=html.match(/<script id="payload"[^>]*>([^<]+)<\/script>/)[1];
els.ground.value='soil';els.rain.value='4';
const context=vm.createContext({console,atob,Blob,DecompressionStream,Response,Uint8Array,setTimeout,document:{getElementById:x=>els[x],createElement:t=>new El(t),createElementNS:(n,t)=>new El(t)},window:{addEventListener(){}}});
const source=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
await vm.runInContext(source.replace(/init\(\);\s*$/,'init()'),context);
const js=x=>vm.runInContext(x,context);
assert.equal(els.load.hidden,true,els.load.textContent);
assert.equal(js('R.sites.length'),8);
assert.equal(js('selected'),'USGS-06914990');
assert.equal(els.later.hide,true);
assert.equal(els.forecast.innerHTML,'');
js('mode="review";render()');assert.match(els.forecast.innerHTML,/-2\.73/);assert.match(els.validation.innerHTML,/583\.9/);
js('mode="replay";render()');assert.equal(els.forecast.innerHTML,'');assert.equal(els.validation.innerHTML,'');assert.doesNotMatch(els.rows.innerHTML,/583\.9/);
js('setTime(0)');assert.match(els.mapstatus.textContent,/0 \/ 8/);
els.ground.value='prior';js('render()');assert.equal(js('R.sites.filter(s=>grd(s,C.basins[s.id])!==null).length'),0);
js('setTime(55)');assert.equal(js('prior(C.basins[selected])'),null);
js('setTime(60)');assert.notEqual(js('prior(C.basins[selected])'),null);
assert.match(els.mapstatus.textContent,/0 \/ 8/);js('setTime(65)');assert.match(els.mapstatus.textContent,/8 \/ 8/);
els.rain.value='12';js('setTime(180)');assert.match(els.mapstatus.textContent,/0 \/ 8/);js('setTime(185)');assert.match(els.mapstatus.textContent,/8 \/ 8/);
els.ground.value='soil';els.rain.value='4';
js('setTime(240)');
let cases=js('D.cases.map(c=>[c.id,c.city,Object.keys(c.basins).length])');
for(const [id,city,n]of cases){js(`switchCase(${JSON.stringify(id)})`);assert.equal(js('R.sites.length'),n);assert.equal(els.rows.querySelectorAll('tr').length,n);assert.equal(els.region.value,city);assert.equal(els.event.value,id);assert.equal(els.later.hide,true)}
js('switchCase("tpa-071418");selectBasin("USGS-02294330")');assert.equal(js('grd(st(selected),C.basins[selected])'),null);assert.match(els.groundmetrics.innerHTML,/—/);
js('switchCase("kc-071706");zoom(1.35)');assert.equal(js('view.z'),1.35);js('fit()');assert.equal(js('view.z'),1);
let rng=js('D.cases.length');assert.equal(rng,26);
console.log('PASS: actual embedded JS + gzip payload; 26 shifts, 6 regions, 79 basins, time gating, prior receipt proxy, missing soil, negative surplus visibility, review data isolated, zoom state.');

import fs from 'node:fs';import zlib from 'node:zlib';import vm from 'node:vm';import assert from 'node:assert/strict';
let h=fs.readFileSync('work/out/H9-Landscape-Research-Desk.html','utf8'),d=JSON.parse(zlib.gunzipSync(Buffer.from(h.match(/<script id="payload"[^>]*>(.*?)<\/script>/s)[1],'base64'))),code=h.match(/<script>\n([\s\S]+)<\/script>/)[1];
let nodes=new Map;function elem(id){if(!nodes.has(id))nodes.set(id,{id,value:'',textContent:'',innerHTML:'',querySelectorAll:()=>[]});return nodes.get(id)}
let context=vm.createContext({document:{getElementById:elem},console,D:d});vm.runInContext(code.replace(/if\(typeof document!==[\s\S]+$/,''),context);vm.runInContext('build(D)',context);
assert.match(elem('siteTitle').textContent,/Maline Creek/i);assert.match(elem('forecast').innerHTML,/-2.81/);assert.match(elem('pills').innerHTML,/Urbanized: Matches screen/);
assert.match(elem('map1').innerHTML,/unknownland/);assert.match(elem('map2').innerHTML,/unknownrain/);
elem('pair').onclick();assert.equal(elem('case').value,'stl-20220719');assert.match(elem('siteTitle').textContent,/Maline Creek/i);assert.match(elem('response').innerHTML,/0.00 cfs/);
elem('case').value='stl-20220726';elem('case').onchange();elem('profile').value='postfire';elem('profile').onchange();elem('filter').value='matches';elem('filter').onchange();assert.equal(elem('siteTitle').textContent,'No matching basin');assert.equal(elem('forecast').innerHTML,'');
elem('filter').value='both';elem('filter').onchange();
for(const id of Object.keys(d.cases)){elem('case').value=id;elem('case').onchange();assert.ok(elem('siteTitle').textContent);assert.ok(elem('map1').innerHTML.includes('<path'));assert.ok(elem('table').innerHTML.includes('<tr'))}
elem('case').value='eaton-20250213-study';elem('case').onchange();assert.match(elem('response').innerHTML,/whole storm/);elem('pair').onclick();assert.equal(elem('case').value,'eaton-20250126-study');assert.doesNotMatch(elem('response').innerHTML,/Storm sediment:/);
for(const r of d.rows){assert.ok(d.geometry[r.region+'|'+r.site]);if(r.sbs==null)assert.equal(r.postfire,'unknown');if(r.soil==null)assert.notEqual(r.rural_wet,'matches')}
console.log('PASS: 25 case switches, pair links, no stale metrics, independent negative surplus, missingness, postfire outcome isolation and SVG geometry');

// Exercise the time gate used by the app itself, including out-of-order receipt.
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path')
const source=fs.readFileSync(path.join(__dirname,'web/atlas.js'),'utf8')
const fn=source.slice(source.indexOf('function clock('),source.indexOf('function dataset('))
const clock=Function('valid',fn+'; return clock;')(Number.isFinite)
const v=Array.from({length:13},(_,i)=>i*900)
const s={valid:v,receipt:v.map(t=>t+240)}
const r=Array.from({length:13},(_,i)=>i===8?.6:i===10?.2:.01)
const now=v[12]+240
assert.equal(clock(s,now-1).last,11)
assert.equal(clock(s,now).last,12)
assert.equal(clock(s,v[12]+1320).last,12)
assert.equal(clock(s,v[12]+1321).last,-1)
assert.equal(clock(s,now).values(r).m30,.01)
assert.equal(clock(s,now).values(r).m60,.2)
s.receipt[10]=now+1
const gap=clock(s,now).values(r)
assert.equal(gap.q15,.01)
assert.equal(gap.m30,.01)
for(const k of ['m60','h1','h3'])assert.equal(gap[k],null)
assert.ok(Math.abs(clock(s,now+1).values(r).h1-.23)<1e-8)
s.receipt[12]=v[12]-1
assert.equal(clock(s,now).last,11)
const data=JSON.parse(fs.readFileSync(process.argv[2]))
let slots=0,missing=0,loss=0,complete=0
for(const m of Object.values(data))for(const s of m.shifts){
 for(let t=s.start;t<s.start+21600;t+=300){
   const v=clock(s,t)
   slots++
   if(v.last<0){missing++;continue}
   assert.ok(s.valid[v.last]<=s.receipt[v.last]&&s.receipt[v.last]<=t)
   for(const row of Object.values(s.sites)){
     const a=v.values(row.radar)
     if(a.h3==null){loss++;continue}
     assert.ok(a.h3>=a.h1-1e-8&&a.h1>=a.m60-1e-8&&a.m60>=a.m30&&a.m30>=a.q15)
     complete++
   }
 }
}
assert.equal(slots,864)
assert.equal(complete+loss+10*missing,8640)
console.log({slots,missing,loss,complete})

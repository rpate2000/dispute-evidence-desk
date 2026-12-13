const {test}=require('node:test'),assert=require('node:assert/strict');
const {analyze,defaults,toCSV}=require('../docs/engine.js');
const row=(id,{r=1,c=1,received=68,due=74,cents=10000,min=12,proof=72}={})=>
 [id,r,c,received,due,cents,min,71,-1,-1,proof,-1,-1];
test('never credits future evidence and accepts deadline day',()=>{
 const x=analyze([row(1),row(2,{proof:75}),row(3,{due:73}),row(4,{proof:-1})],defaults);
 assert.deepEqual(x.counts,{ready:1,gap:2,late:1,queued:1});
 assert.deepEqual(x.matrix[1][3],{required:4,missing:2});
});
test('honors reason, channel, minimum amount and dates together',()=>{
 const rs=[row(1),row(2,{r:2}),row(3,{c:2}),row(4,{received:49}),row(5,{cents:100}),row(6,{due:87})];
 assert.equal(analyze(rs,{...defaults,reason:1,channel:1,minCents:9000,lookback:14,horizon:5}).total,1);
});
test('skip unfit teams and reserve time without marking gaps eligible',()=>{
 const rs=[row(1,{cents:30000,min:42}),row(2,{cents:20000,min:18}),row(3,{cents:11000,min:10}),row(4,{cents:90000,proof:80,min:2})];
 const x=analyze(rs,{...defaults,capacity:28,sort:'value'});
 assert.deepEqual(x.trace.filter(z=>z.selected).map(z=>z.id),[2,3]);
 assert.equal(x.used,28);assert.equal(x.selectedCents,31000);
});
test('priority changes selection and zero minutes does not select',()=>{
 const rs=[row(1,{due:74,cents:20000,min:18}),row(2,{due:75,cents:30000,min:18})];
 assert.equal(analyze(rs,{...defaults,capacity:18}).trace[0].id,1);
 assert.equal(analyze(rs,{...defaults,capacity:18,sort:'value'}).trace[0].id,2);
 assert.equal(analyze(rs,{...defaults,capacity:0}).counts.queued,0);
});
test('exact cents and scenario controls in the evidence export',()=>{
 const s={...defaults,capacity:24},x=analyze([row(1,{cents:10313})],s);
 const lines=toCSV(x,s).trim().split('\r\n');
 assert.match(lines[1],/^D-000001,Duplicate,Web,68,74,10313,12,ready,1,74,24,15,0,24,risk$/);
});

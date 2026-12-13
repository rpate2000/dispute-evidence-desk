"use strict";
const fs=require('node:fs');
const {analyze,defaults}=require('../docs/engine.js');
const {rows,settings}=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(settings.map(s=>{
 const r=analyze(rows,{...defaults,...s});
 return [r.total,r.counts,r.used,r.selectedCents,r.matrix,r.trace.filter(z=>z.selected).map(z=>z.id)];
})));

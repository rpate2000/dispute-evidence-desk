(function(root,factory){if(typeof module==='object'&&module.exports)module.exports=factory();else root.Desk=factory();})(typeof globalThis==='object'?globalThis:this,()=>{
'use strict';
const reasons=['Delivery','Duplicate','Cancellation','Service'],channels=['Store','Web','App'],
      evidence=['Transaction','Delivery proof','Customer contact','Second charge','Cancellation record','Terms'],
      requires=[[0,1,2],[0,3],[0,4,5],[0,2,5]],
      defaults={asOf:74,lookback:24,reason:'all',channel:'all',horizon:15,minCents:0,capacity:480,sort:'risk'};
function analyze(rows,s){
 const visible=[],counts={ready:0,gap:0,late:0,queued:0},matrix=reasons.map(()=>evidence.map(()=>({required:0,missing:0})));
 for(const r of rows){
  const [id,reason,channel,received,deadline,cents,minutes]=r;
  if(received>s.asOf||received<s.asOf-s.lookback+1||s.reason!=='all'&&reason!==s.reason||
   s.channel!=='all'&&channel!==s.channel||deadline>s.asOf+s.horizon||cents<s.minCents)continue;
  const need=requires[reason], seen=need.filter(k=>r[7+k]>=0 && r[7+k]<=s.asOf);
  for(const k of need){const cell=matrix[reason][k];cell.required++;if(!seen.includes(k))cell.missing++;}
  const status=deadline<s.asOf?'late':seen.length!==need.length?'gap':'ready';
  counts[status]++;
  visible.push({id,reason,channel,received,deadline,cents,minutes,seen,status,selected:false});
 }
 const priority=(s.sort==='value'?(a,b)=>b.cents-a.cents||a.deadline-b.deadline||
   a.minutes-b.minutes||a.id-b.id:(a,b)=>a.deadline-b.deadline||b.cents-a.cents||a.minutes-b.minutes||a.id-b.id);
 const queue=visible.filter(x=>x.status==='ready').sort(priority);
 let remaining=s.capacity,selectedCents=0,eligibleCents=0;
 for(const x of queue){eligibleCents+=x.cents;if(x.minutes>remaining)continue;
   remaining-=x.minutes;x.selected=true;counts.queued++;selectedCents+=x.cents;}
 const trace=[...visible].sort((a,b)=>Number(b.selected)-Number(a.selected)||priority(a,b));
 return {total:visible.length,counts,matrix,trace,used:s.capacity-remaining,remaining,selectedCents,eligibleCents};
}
function toCSV(x,s){
 const ignored=['late','gap','ready'].reduce((a,k)=>(a[k]=k,a),{});
 return ['case_id,reason,channel,received_day,deadline_day,amount_cents,review_minutes,status,selected,as_of_day,lookback_days,horizon_days,min_amount_cents,analyst_minutes,priority',...x.trace.map(z=>[
   'D-'+String(z.id).padStart(6,'0'),reasons[z.reason],channels[z.channel],z.received,z.deadline,z.cents,z.minutes,ignored[z.status],
   Number(z.selected),s.asOf,s.lookback,s.horizon,s.minCents,s.capacity,s.sort
 ].join(','))].join('\r\n')+'\r\n';
}
return {defaults,reasons,channels,evidence,requires,analyze,toCSV};
});

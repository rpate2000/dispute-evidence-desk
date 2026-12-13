(() => {
'use strict';
const $=id=>document.getElementById(id);
const d=window.Desk,data=window.DISPUTE_ROWS, ui=$('scope');
const fields=Object.keys(d.defaults), scope=new Set(fields.slice(0,6));
const detailCash=new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'});
const cfmt=c=>detailCash.format(c/100);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const add=(id,val,label)=>$(id).add(new Option(label,val));
for(let day=35;day<=105;day++)add('asOf',day,'Day '+day);
d.reasons.forEach((x,i)=>add('reason',i,x));
d.channels.forEach((x,i)=>add('channel',i,x));
const label=Object.fromEntries(fields.map(f=>[f,$(f).parentElement.firstChild.textContent.trim()]));
const pretty=(f,s)=>[...$(f).options].find(o=>o.value===String(s[f]))?.textContent||s[f];
const setAll=s=>fields.forEach(f=>{$(f).value=s[f]});
const readAll=()=>Object.fromEntries(fields.map(f=>[f,/^(all|value|risk)$/.test($(f).value)?$(f).value:Number($(f).value)]));
let current,old;
function update(reason){
 const s=readAll(),x=d.analyze(data,s),q=x.counts;
 const diff=old&&fields.filter(f=>old.s[f]!==s[f]);
 const prefix=reason==='reset'?'Reset to the original synthetic scenario.':!old?'Starting scenario. Try changing the deadline horizon or review budget.':diff.length?
  (scope.has(diff[0])?'Scope filter':'Planning scenario')+' · '+label[diff[0]]+': '+pretty(diff[0],old.s)+' → '+pretty(diff[0],s)+'.':'No setting changed.';
 const movements=old?[['cases in scope',old.x.total,x.total],['cases scheduled',old.x.counts.queued,q.queued],['minutes used',old.x.used,x.used],['scheduled disputed value',old.x.selectedCents,x.selectedCents]].filter(a=>a[1]!==a[2]):[];
 const delta=movements.map(([k,a,b])=>k+' '+(k.includes('value')?cfmt(a):a)+' → '+(k.includes('value')?cfmt(b):b)).join('; ');
 $('change').textContent=prefix+(delta?' Compared with the preceding view: '+delta+'.':old?' Key totals unchanged.':'');
 $('count-set').textContent=q.queued;
 $('value-set').textContent=cfmt(x.selectedCents);
 $('time-set').textContent=x.used+' / '+s.capacity;
 $('matrix').innerHTML='<thead><tr><th scope="col">Reason</th>'+d.evidence.map(e=>'<th scope="col">'+esc(e)+'</th>').join('')+'</tr></thead><tbody>'+d.reasons.map((r,i)=>'<tr><th scope="row">'+esc(r)+'</th>'+x.matrix[i].map(cell=>cell.required?
  `<td>${cell.missing} / ${cell.required}<span class="meter" aria-hidden="true" style="--ratio:${Math.round(cell.missing/cell.required*100)}%"></span></td>`
  :'<td aria-label="No required evidence in scope">—</td>').join('')+'</tr>').join('')+'</tbody>';
 $('scope-meta').textContent=x.total+' cases from '+data.length.toLocaleString()+' synthetic records · snapshot day '+s.asOf+' · Due on the snapshot day is not expired.';
 const bands=[[q.queued,'Scheduled','chosen'],[q.ready-q.queued,'Ready but not scheduled',''],[q.gap,'Missing evidence',''],[q.late,'Expired','']];
 $('bands').innerHTML=bands.map(([n,k,c])=>`<li class="${c}"><strong>${n}</strong> ${k}</li>`).join('');
 $('cases').innerHTML=x.trace.length?x.trace.slice(0,12).map(z=>{
  const status=z.selected?'Scheduled':z.status==='ready'?'Ready · not scheduled':z.status==='gap'?'Missing evidence':'Expired';
  const proof=z.seen.length+' / '+d.requires[z.reason].length;
  return `<tr class="${z.selected?'picked':''}"><th scope="row">D-${String(z.id).padStart(6,'0')}</th><td>${d.reasons[z.reason]}</td><td>${proof}</td><td>Day ${z.deadline}</td><td>${cfmt(z.cents)}</td><td>${z.minutes}</td><td>${status}</td></tr>`;
 }).join(''):'<tr><td colspan="7">Nothing matches. Lower the minimum value or widen the intake window.</td></tr>';
 $('download').disabled=!x.total;
 old={s,x};current=old;
}
ui.addEventListener('change',()=>update());
ui.addEventListener('submit',e=>e.preventDefault());
$('reset').addEventListener('click',()=>{setAll(d.defaults);update('reset')});
$('download').addEventListener('click',()=>{
 const href=URL.createObjectURL(new Blob([d.toCSV(current.x,current.s)],{type:'text/csv;charset=utf-8'}));
 const a=document.createElement('a');a.href=href;a.download='dispute-review-day-'+current.s.asOf+'.csv';
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(href),1000);
});
setAll(d.defaults);update();
})();

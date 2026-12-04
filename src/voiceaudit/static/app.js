'use strict';
const $ = id => document.getElementById(id);
const esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num = x => Number(x || 0).toLocaleString();
let page='overview', offset=0, records=new Map(), demoSeed=Date.now()%100000000;
const titles={
  overview:['Safety overview','Monitor call-level findings and investigate exceptions.'],
  calls:['Audit explorer','Search, filter and inspect individual call-level findings.'],
  queue:['Review queue','Open calls that still require a human decision.'],
  policies:['Policy library','Deterministic safety invariants used by the verification engine.'],
  benchmarks:['Performance lab','Throughput, latency and paraphrase-stress evidence.']
};

async function api(path, body){
  const r = await fetch(path, body===undefined ? {} : {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)});
  const d = await r.json();
  if(!r.ok) throw Error(d.error || 'Request failed');
  return d;
}
function notice(t){$('notice').hidden=false; $('notice').textContent=t;}
function pill(v){return `<span class="pill ${esc(v)}">${esc(v)}</span>`;}
function sevClass(n){return n==='PASS'?'pass':n==='REVIEW'?'review':'fail';}

function setupTilt(){}
function initBackground(){}
let points=[], angle=.65, projected=[], selected=null;
function plot(){
 const canvas=$('landscape'); if(!canvas||canvas.offsetWidth===0)return;
 const width=canvas.clientWidth,height=350,dpr=Math.min(devicePixelRatio||1,2);canvas.width=width*dpr;canvas.height=height*dpr;const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);
 const scale=Math.min(width/15,24), cx=width/2, cy=height*.63;
 function project(x,y,z){const a=x*Math.cos(angle)-z*Math.sin(angle),b=x*Math.sin(angle)+z*Math.cos(angle);return [cx+a*scale,cy+b*scale*.42-y*scale*.7,b];}
 ctx.strokeStyle='#dbe2d7';ctx.lineWidth=1;for(let i=-5;i<=5;i++){for(let j=0;j<2;j++){let a=j?project(i,0,-5):project(-5,0,i),b=j?project(i,0,5):project(5,0,i);ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();}}
 const max=Math.max(1,...points.map(r=>r.risk)); projected=points.map((r,i)=>{const x=i%10-4.5,z=Math.floor(i/10)-4.5,y=r.risk/max*6;return {r,p:project(x,y,z),base:project(x,0,z)};}).sort((a,b)=>a.p[2]-b.p[2]);
 const colors={PASS:'#297857',REVIEW:'#b77a22',FAIL:'#ba4938'};for(const v of projected){ctx.strokeStyle='#c9d1c6';ctx.beginPath();ctx.moveTo(v.base[0],v.base[1]);ctx.lineTo(v.p[0],v.p[1]);ctx.stroke();ctx.fillStyle=colors[v.r.verdict];ctx.beginPath();ctx.arc(v.p[0],v.p[1],v.r.id===selected?7:4.5,0,Math.PI*2);ctx.fill();}
 ctx.fillStyle='#64736a';ctx.font='11px Segoe UI';ctx.fillText('Risk height · normalized to sample maximum '+max,12,18);
}
let drag=null;const canvas=$('landscape');canvas.addEventListener('pointerdown',e=>{drag={x:e.clientX,start:e.clientX};canvas.setPointerCapture(e.pointerId);});canvas.addEventListener('pointermove',e=>{if(!drag)return;angle+=(e.clientX-drag.x)*.012;drag.x=e.clientX;plot();});canvas.addEventListener('pointerup',e=>{if(!drag)return;const moved=Math.abs(e.clientX-drag.start);drag=null;if(moved>5)return;const rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;const hit=[...projected].reverse().find(v=>Math.hypot(v.p[0]-x,v.p[1]-y)<10);if(hit){selected=hit.r.id;plot();inspect(hit.r);}});canvas.addEventListener('pointercancel',()=>drag=null);$('rotate').onclick=()=>{angle+=.4;plot();};addEventListener('resize',plot);
function table(items){
  if(!items.length) return '<div class="empty">No matching audit records.</div>';
  items.forEach(r=>records.set(r.id,r));
  return '<div class="tablewrap"><table><thead><tr><th>Call ID</th><th>Verdict</th><th>Risk</th><th>Findings</th><th>Source</th><th>Review status</th><th></th></tr></thead><tbody>'+
    items.map(r=>`<tr><td>${esc(r.id)}</td><td>${pill(r.verdict)}</td><td>${num(r.risk)}</td><td>${r.violations.length}</td><td>${esc(r.source)}</td><td>${esc(r.status)}</td><td><button class="link" data-id="${esc(r.id)}">Inspect →</button></td></tr>`).join('')+
    '</tbody></table></div>';
}

async function overview(){
  const [s, recent] = await Promise.all([api('/api/summary'), api('/api/calls?limit=100')]);
  const c=s.counts, total=s.total;
  const metrics=[
    ['Audited calls', total, 'Persisted unique records', '◎'],
    ['Pass rate', total?(((c.PASS||0)*100)/total).toFixed(1)+'%':'0.0%', 'Share of calls with no detected violation', '◌'],
    ['Critical failures', c.FAIL||0, 'Immediate investigation required', '▲'],
    ['Open review cases', s.open, 'Awaiting analyst decision', '◇']
  ];
  $('kpis').innerHTML=metrics.map(m=>`<div class="kpi shell-panel tilt interactive"><div class="kpi-top"><span>${m[0]}</span><div class="icon">${m[3]}</div></div><strong>${esc(m[1])}</strong><small>${m[2]}</small><div class="shine"></div></div>`).join('');
  setupTilt();
  points=recent.items; points.forEach(r=>records.set(r.id,r)); plot();
  $('outcomes').innerHTML = '<div class="outcome-grid">'+['PASS','REVIEW','FAIL'].map(v=>`<div class="outcome-card ${sevClass(v)}"><div class="barline">${pill(v)} <strong>${num(c[v])}</strong></div><progress max="${total||1}" value="${c[v]||0}"></progress><p>${total?((c[v]||0)*100/total).toFixed(1):'0.0'}% of audits</p></div>`).join('') + `</div><p style="margin-top:14px">Source mix: ${Object.entries(s.sources).map(([k,v])=>`${esc(k)} ${num(v)}`).join(' · ')||'No data'}</p>`;
  const codes=Object.entries(s.codes).slice(0,8), max=Math.max(1,...codes.map(x=>x[1]));
  $('findings').innerHTML = codes.length ? `<div class="progress-list">${codes.map(([k,v])=>`<div class="metric-bar"><div class="barline"><span>${esc(k.replaceAll('_',' '))}</span><b>${num(v)}</b></div><progress max="${max}" value="${v}"></progress></div>`).join('')}</div>` : '<div class="empty">No findings yet.</div>';
  $('recent').innerHTML = table(recent.items.slice(0,6));
}

async function calls(){
  const d=await api('/api/calls?'+new URLSearchParams({q:$('search').value, verdict:$('filter').value, offset, limit:25}));
  $('calltable').innerHTML = table(d.items);
  $('pageinfo').textContent = `${d.total ? offset+1 : 0}–${Math.min(offset+25,d.total)} of ${num(d.total)}`;
  $('prev').disabled = offset===0;
  $('next').disabled = offset+25>=d.total;
}

async function queue(){
  const d=await api('/api/calls?status=open&limit=100');
  $('queuetable').innerHTML = `<p>${num(d.total)} open cases · showing up to 100. Use Audit explorer to find a specific call.</p>`+table(d.items);
}

async function policies(){
  const d=await api('/api/policies');
  $('policygrid').innerHTML = d.map((r,i)=>`<article class="policy shell-panel tilt interactive"><div class="sectionhead"><div class="rule-no">Rule ${String(i+1).padStart(2,'0')}</div>${pill(r.severity)}</div><h3>${esc(r.code)}</h3><p>${esc(r.description)}</p></article>`).join('');
  setupTilt();
}

function gauge(label,pct){
  return `<div class="gauge"><div class="dial" style="--pct:${pct}%"><div class="dial-label">${pct.toFixed(1)}%</div></div><h3>${esc(label)}</h3><p>Higher values indicate stronger synthetic benchmark performance.</p></div>`;
}

async function benchmarks(){
  const d=await api('/api/benchmarks');
  const entries=Object.entries(d);
  $('benchgrid').innerHTML = entries.length ? entries.map(([k,r])=>`<article class="bench-card shell-panel tilt interactive"><div class="sectionhead"><div><h2>${esc(k.replaceAll('_',' '))}</h2><p>Synthetic workload · seed ${r.seed} · ${r.workers} workers · ${r.paraphrase_rate*100}% paraphrase rate</p></div></div><div class="metricrow">${[['Calls',num(r.calls)],['Calls / sec',num(r.end_to_end_calls_per_sec)],['P95 latency',r.audit_latency_us.p95+' µs'],['Precision',(r.micro.precision*100).toFixed(2)+'%'],['Recall',(r.micro.recall*100).toFixed(2)+'%']].map(([a,b])=>`<div><small>${a}</small><strong>${b}</strong></div>`).join('')}</div><div class="gauge-strip">${gauge('Precision',r.micro.precision*100)}${gauge('Recall',r.micro.recall*100)}</div><div class="tablewrap"><table><thead><tr><th>Invariant</th><th>TP</th><th>FP</th><th>FN</th><th>Precision</th><th>Recall</th></tr></thead><tbody>${Object.entries(r.per_invariant).map(([c,m])=>`<tr><td>${esc(c)}</td><td>${m.tp}</td><td>${m.fp}</td><td>${m.fn}</td><td>${m.precision}</td><td>${m.recall}</td></tr>`).join('')}</tbody></table></div><p style="margin-top:14px">Template-generated labels do not establish real-world field accuracy.</p></article>`).join('') : '<article class="bench-card shell-panel">No benchmark reports. Run the benchmark or seed demo data first.</article>';
  setupTilt();
}

async function refresh(){
  try{ await ({overview,calls,queue,policies,benchmarks}[page])(); }
  catch(e){ notice(e.message); }
}
function navigate(p){
  page=p;
  Object.keys(titles).forEach(k=>$(k).hidden=k!==p);
  document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.page===p));
  $('heading').textContent=titles[p][0];
  $('subtitle').textContent=titles[p][1];
  refresh();
}

function inspect(r){if(!r)return;
    $('detailbody').innerHTML = `<h2>${esc(r.id)}</h2><p>${pill(r.verdict)} · ${esc(r.source)} · ${r.turns} turns · policy ${esc(r.policy)}</p><p>Soft risk score: ${r.risk} · status: ${esc(r.status)}</p><h3>Finding witnesses</h3>${r.violations.map(v=>`<div class="detail-card">${pill(v.severity)} <b>${esc(v.code)}</b><br><small>${v.turn<0?'system error':'turn '+(v.turn+1)}</small></div>`).join('') || '<p>No detected violations.</p>'}<p>Raw transcript text is intentionally not retained in the audit ledger.</p>${r.status==='open'?'<div class="actions"><button class="primary" data-decision="confirmed">Confirm</button><button class="secondary" data-decision="dismissed">Dismiss</button><button class="secondary" data-decision="escalated">Escalate</button></div>':''}`;
    $('detail').dataset.id=r.id; selected=r.id; $('context-label').textContent='Context: '+r.id; $('plot-selection').textContent=r.id+' · '+r.verdict+' · risk '+r.risk; $('detail').showModal();
}
document.addEventListener('click', async e => {
  const b=e.target.closest('button'); if(!b) return;
  if(b.dataset.page) navigate(b.dataset.page);
  if(b.dataset.question)$('question').value=b.dataset.question;
  if(b.dataset.id)inspect(records.get(b.dataset.id));
  if(b.dataset.decision){
    try{ await api('/api/review',{id:$('detail').dataset.id,decision:b.dataset.decision}); $('detail').close(); notice('Review decision recorded. Original verdict retained.'); refresh(); }
    catch(err){ notice(err.message); }
  }
});
$('close').onclick=()=>$('detail').close();
$('refresh').onclick=refresh;
$('prev').onclick=()=>{ offset=Math.max(0,offset-25); calls(); };
$('next').onclick=()=>{ offset+=25; calls(); };
$('filter').onchange=()=>{ offset=0; calls(); };
$('search').oninput=()=>{ offset=0; calls(); };
$('demo').onclick=async()=>{
  const b=$('demo'); b.disabled=true;
  try{ const d=await api('/api/demo',{count:200,seed:demoSeed++}); notice(`${d.inserted} synthetic calls audited; ${d.duplicates} duplicates skipped.`); await refresh(); }
  catch(e){ notice(e.message); }
  finally{ b.disabled=false; }
};
$('file').onchange=async()=>{
  const f=$('file').files[0]; if(!f) return;
  try{
    if(f.size>5*1024*1024) throw Error('File exceeds 5 MiB limit');
    const t=await f.text(); let rows;
    if(f.name.endsWith('.jsonl')) rows=t.split(/\r?\n/).filter(x=>x.trim()).map(JSON.parse);
    else { const v=JSON.parse(t); rows=Array.isArray(v)?v:v.calls||[v]; }
    const d=await api('/api/audit',{calls:rows});
    notice(`${d.inserted} calls audited; ${d.duplicates} duplicates skipped.`); await refresh();
  }catch(e){ notice(e.message); }
  finally{ $('file').value=''; }
};

$('clear-context').onclick=()=>{selected=null;$('context-label').textContent='Context: all audits';plot();};
api('/api/copilot/status').then(d=>{$('ai-status').textContent=d.enabled?'Groq ready':'Not configured';}).catch(()=>{$('ai-status').textContent='Unavailable';});
function message(text,role){const p=document.createElement('p');p.className='message '+role;p.textContent=text;$('chat').append(p);$('chat').scrollTop=$('chat').scrollHeight;}
$('chat-form').onsubmit=async e=>{e.preventDefault();const q=$('question').value.trim();if(!q)return;$('send').disabled=true;message(q,'user');$('question').value='';try{const d=await api('/api/copilot',{question:q,call_id:selected});message(d.answer,'assistant-answer');}catch(err){message(err.message,'assistant-answer');}finally{$('send').disabled=false;}};
navigate('overview');

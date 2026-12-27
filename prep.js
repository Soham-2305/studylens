let psub='';
async function prepView(v,n){const d=await call('/prep/data');if(n!==seq)return;const m=$('main'),again=()=>render(v);
 const input=(p,label,value='',type='text')=>{const i=make('input','user-input','',p);i.type=type;i.placeholder=label;i.setAttribute('aria-label',label);i.value=value??'';return i};
 const area=(p,label,value='')=>{const a=make('textarea','','',p);a.placeholder=label;a.setAttribute('aria-label',label);a.value=value;a.style.cssText='width:100%;min-height:6rem';return a};
 const act=(p,label,url,body,sure)=>{const b=btn(p,label,async()=>{if(sure&&!b.dataset.sure){b.dataset.sure=1;return say(sure)}await call(url,body);again()});return b};
 const subjects=[...new Set([...d.entries,...d.questions].map(x=>x.subject))];if(!subjects.includes(psub))psub=subjects[0]||'';
 const pick=make('select','','',m);pick.setAttribute('aria-label','Subject');subjects.forEach(s=>make('option','',s,pick));pick.value=psub;pick.onchange=()=>{psub=pick.value;again()};
 const E=d.entries.filter(e=>e.subject===psub),Q=d.questions.filter(q=>q.subject===psub),live=d.maps.filter(x=>x.status!=='rejected');
 const linked=e=>live.filter(x=>x.entry===e.id).map(x=>({...x,q:Q.find(q=>q.id===x.question)})).filter(x=>x.q);
 const cite=q=>`${q.text} (${q.marks?q.marks+' marks, ':''}${q.paper_name}, ${q.year||'year unknown'}, page ${q.page})`;
 const notes=(p,e)=>e.notes.forEach(x=>btn(p,`Study notes: ${x.title} (p.${x.page})`,()=>open_(x.id)));
 if(v==='syllabus'){const f=make('div','row','',m);make('strong','','Add syllabus topics',f);const S=input(f,'Subject name',psub),file=input(f,'Syllabus PDF','','file');file.accept='.pdf';const t=area(f,'Unit 1: Title\n- Topic\n- Topic');
  file.onchange=async()=>{const x=await send('/upload',{headers:{'X-User':encodeURIComponent($('user').value.trim()),'X-Kind':'syllabus'},body:file.files[0]});t.value=x.draft;say('Check and correct the draft, then press Save topics. Nothing is saved yet.')};
  act(f,'Save topics','/prep/add',{get subject(){psub=S.value.trim();return psub},get text(){return t.value}});
  if(!E.length)return make('div','empty','No topics yet. Upload a syllabus or type it above.',m);
  act(m,'Match questions by words','/prep/match',{subject:psub});act(m,'Match unassigned with Sarvam (uses credits)','/prep/ai-match',{subject:psub});
  const count=e=>linked(e).filter(x=>x.status==='confirmed').length,max=Math.max(1,...E.map(count));
  make('p','topic-meta','Bars count confirmed matches only. Suggested matches are listed but excluded until you confirm. Past frequency does not predict the next exam.',m);
  const units={};E.forEach(e=>(units[e.unit||'No unit']=units[e.unit||'No unit']||[]).push(e));
  for(const [u,list] of Object.entries(units)){make('h2','',`${u} · ${list.reduce((a,e)=>a+count(e),0)} confirmed`,m);for(const e of list){const r=make('details','row','',m),L=linked(e),years=[...new Set(L.filter(x=>x.status==='confirmed').map(x=>x.q.year).filter(Boolean))];
    const s=make('summary','',`${e.chapter?e.chapter+' › ':''}${e.topic} · ${count(e)} confirmed, ${L.length-count(e)} suggested${years.length>1?' · asked in '+years.sort().join(', '):''}${L.length?'':' · no PYQ coverage observed'}${e.review?' · please review':''} `,r);const bar=make('meter','','',s);bar.max=max;bar.value=count(e);
    L.forEach(x=>{const row=make('div','topic-meta',`${cite(x.q)} [${x.status}] ${x.why}`,r);const body={question:x.question,entry:e.id,why:x.why};if(x.status!=='confirmed')act(row,'Confirm','/prep/map',{...body,status:'confirmed'});act(row,'Remove match','/prep/map',{...body,status:'rejected'})});notes(r,e);
    const U=input(r,'Unit',e.unit),C=input(r,'Chapter',e.chapter),T=input(r,'Topic',e.topic),D=input(r,'Completed','','checkbox'),H=input(r,'Difficult','','checkbox');D.checked=!!e.done;H.checked=!!e.hard;D.before('Completed ');H.before(' Difficult ');
    act(r,'Save','/prep/entry',{id:e.id,get unit(){return U.value},get chapter(){return C.value},get topic(){return T.value},get done(){return D.checked},get hard(){return H.checked}});act(r,'Move up','/prep/up',{id:e.id});act(r,'Delete topic','/prep/remove',{id:e.id},'Press again to delete this topic and its matches.')}}
  const free=Q.filter(q=>!live.some(x=>x.question===q.id&&E.some(e=>e.id===x.entry)));make('h2','',`Unassigned questions: ${free.length}`,m);
  free.forEach(q=>{const r=make('div','row',cite(q),m),s=make('select','','',r);s.setAttribute('aria-label','Assign to topic');make('option','','Assign to topic…',s).value='';E.forEach(e=>make('option','',e.topic,s).value=e.id);s.onchange=async()=>{if(s.value){await call('/prep/map',{question:q.id,entry:+s.value,status:'confirmed'});again()}}});return}
}

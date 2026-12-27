let tk=0,au=null,auUrl=null,audioReset=null;
function audioStop(){tk++;if(au){au.onended=au.ontimeupdate=au.onpause=au.onplay=null;au.pause();au.removeAttribute('src');au=null}if(auUrl){URL.revokeObjectURL(auUrl);auUrl=null}audioReset&&audioReset()}
window.addEventListener('pagehide',audioStop);
function listenPanel(parent,c){
 const items=[['Simple explanation',c.explanation],['Detailed explanation',c.detailed],['Full exam answer',c.points.map(p=>p.text).join(' ')],['Memory aid',c.mnemonic],...c.points.map((p,i)=>[`Answer point ${i+1}: ${p.concept}`,p.text])].filter(x=>x[1]);
 const box=make('div','player','',parent);make('strong','','Listen',box);const pick=make('select','','',box);pick.setAttribute('aria-label','What to read');items.forEach(x=>make('option','',x[0],pick));
 const lang=langSelect(box,'Listen in'),preview=make('div','preview','',box),info=make('div','topic-meta','',box),row=make('div','prow','',box);
 const b=(label,f)=>{const x=make('button','small-btn',label,row);x.type='button';x.onclick=f;return x};
 const bar=make('input','','',box);bar.type='range';bar.min=0;bar.step=0.1;bar.setAttribute('aria-label','Seek');const time=make('div','topic-meta','',box),status=make('div','topic-meta','',box);status.setAttribute('role','status');
 const clock=s=>isFinite(s)?`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`:'0:00';
 const tick=()=>{bar.max=au&&au.duration||0;bar.value=au?au.currentTime:0;time.textContent=`${clock(au?au.currentTime:0)} / ${clock(au&&au.duration)}`};
 const set=(state,msg)=>{box.dataset.state=state;status.textContent=msg;play.textContent=state==='playing'?'Pause':'Play';play.disabled=pick.disabled=state==='loading';[stop,replay,back,fwd,bar].forEach(x=>x.disabled=!au||state==='loading');tick()};
 const start=()=>au.play().catch(()=>set('paused','Press Play to start.'));
 async function load(){audioStop();const mine=tk;set('loading','Preparing audio…');let r;try{r=await call('/speak',{text:items[pick.selectedIndex][1],lang:lang.value})}catch(e){if(mine===tk)set('error',`Audio failed. ${e&&e.message||''} Press Play to try again.`);return}if(mine!==tk)return;
  auUrl=URL.createObjectURL(new Blob([Uint8Array.from(atob(r.audio),x=>x.charCodeAt(0))],{type:'audio/wav'}));au=new Audio(auUrl);if(lang.value!=='en-IN')preview.textContent=r.text;const saved=r.new_characters?'':' (saved audio, no credits used)';
  au.onloadedmetadata=au.ontimeupdate=tick;au.onplay=()=>set('playing','Playing'+saved);au.onpause=()=>{if(au&&!au.ended&&box.dataset.state==='playing')set('paused','Paused')};au.onended=()=>set('completed','Finished');set('paused','Ready');start()}
 const play=b('Play',()=>!au?load():au.paused?start():au.pause());
 const stop=b('Stop',()=>{au.pause();au.currentTime=0;set('stopped','Stopped')}),replay=b('Replay',()=>{au.currentTime=0;start()});
 const back=b('−10s',()=>{au.currentTime=Math.max(0,au.currentTime-10);tick()}),fwd=b('+10s',()=>{au.currentTime=Math.min(au.duration,au.currentTime+10);tick()});
 bar.oninput=()=>{au.currentTime=+bar.value;tick()};
 const choose=()=>{audioStop();const t=items[pick.selectedIndex][1];preview.textContent=t;info.textContent=`Reading: ${items[pick.selectedIndex][0]} · ${t.length} characters · new audio costs about ₹${(t.length*0.003).toFixed(2)}, saved audio is free`;set('idle','Not playing')};
 pick.onchange=lang.onchange=choose;choose();audioReset=()=>{if(box.isConnected&&box.dataset.state!=='loading')set('idle','Not playing')};
 return text=>{const i=items.findIndex(x=>x[0].startsWith('Answer point')&&x[1]===text);if(i>=0){pick.selectedIndex=i;choose();box.scrollIntoView({block:'center'})}}}

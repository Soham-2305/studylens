function draw(parent,text){const edges=[],notes=[],attrs={};text.split('\n').forEach(l=>{let m;if(m=/^\s*#\s*([^:]+):\s*(.+)$/.exec(l))notes.push([m[1],m[2]]);else if(m=/^(.+?)->([^:]+)(?::(.*))?$/.exec(l))edges.push([m[1].trim(),m[2].trim(),(m[3]||'').trim()]);else if(m=/^\s*([^.]+?)\s\.\s(.+)$/.exec(l))(attrs[m[1].trim()]=attrs[m[1].trim()]||[]).push(...m[2].split(',').map(x=>x.trim()))});
 const nodes=[...new Set(edges.flatMap(e=>[e[0],e[1]]))],level=Object.fromEntries(nodes.map(n=>[n,0]));for(let i=0;i<nodes.length;i++)edges.forEach(([a,b])=>{if(level[b]<=level[a]&&level[a]<nodes.length-1)level[b]=level[a]+1});
 const bare=n=>n.replace(/^[([<]\s*|\s*[)\]>]$/g,''),list=n=>attrs[bare(n)]||[],high=n=>36+list(n).length*15;
 const rows={},at={};nodes.forEach(n=>(rows[level[n]]=rows[level[n]]||[]).push(n));const W=Math.max(1,...Object.values(rows).map(r=>r.length))*190,keys=Object.keys(rows).sort((a,b)=>a-b);let top=12;keys.forEach(k=>{const tall=Math.max(...rows[k].map(high));rows[k].forEach((n,i)=>at[n]=[(i+.5)*W/rows[k].length,top+high(n)/2]);top+=tall+60});
 const ns='http://www.w3.org/2000/svg',el=(t,a,p,txt)=>{const e=document.createElementNS(ns,t);for(const k in a)e.setAttribute(k,a[k]);if(txt)e.textContent=txt;p.append(e);return e};
 const wrap=make('div','','',parent);wrap.style.overflowX='auto';const s=el('svg',{width:W,height:top,role:'img','aria-label':'Diagram',style:'font-size:12px'},wrap);
 el('path',{d:'M0 0L8 4L0 8z',fill:'#635bdf'},el('marker',{id:'arrow',markerWidth:8,markerHeight:8,refX:7,refY:4,orient:'auto'},el('defs',{},s)));
 edges.forEach(([a,b,l])=>{const[x1,y1]=at[a],[x2,y2]=at[b],d=y2>y1?1:-1;el('line',{x1,y1:y1+d*high(a)/2,x2,y2:y2-d*high(b)/2,stroke:'#635bdf','marker-end':'url(#arrow)'},s);if(l)el('text',{x:(x1+x2)/2+4,y:(y1+y2)/2,fill:'currentColor'},s,l)});
 const look={fill:'#eeecff',stroke:'#635bdf'};
 nodes.forEach(n=>{const[x,y]=at[n],h=high(n),t=y-h/2;
  if(n[0]==='(')el('ellipse',{cx:x,cy:y,rx:85,ry:h/2,...look,'data-shape':'process'},s);
  else if(n[0]==='<')el('polygon',{points:`${x},${t-6} ${x+90},${y} ${x},${y+h/2+6} ${x-90},${y}`,...look,'data-shape':'decision'},s);
  else if(n[0]==='['){el('rect',{x:x-85,y:t,width:170,height:h,fill:'#eeecff','data-shape':'store'},s);[t,t+h].forEach(v=>el('line',{x1:x-85,x2:x+85,y1:v,y2:v,stroke:'#635bdf','stroke-width':2},s))}
  else el('rect',{x:x-85,y:t,width:170,height:h,rx:list(n).length?0:8,...look,'data-shape':list(n).length?'entity':'box'},s);
  el('text',{x,y:t+22,'text-anchor':'middle',fill:'#171b33','font-weight':list(n).length?'bold':'normal'},s,bare(n).slice(0,26));list(n).forEach((a,i)=>el('text',{x:x-75,y:t+40+i*15,fill:'#171b33'},s,a))});
 list_(parent,'Components and connections',[...notes.map(x=>`${x[0]}: ${x[1]}`),...edges.map(([a,b,l])=>`${a} leads to ${b}${l?' ('+l+')':''}`)])}
let drawing=false;
function drawButton(){const b=$('generate');if(b){b.disabled=drawing;b.textContent=drawing?'Generating…':'Generate from notes (uses credits)'}}
async function diagramView(v,n){const m=$('main'),d=await call('/diagram/list');if(n!==seq)return;if(!d.topics.length)return make('div','empty','Upload notes first. Diagrams are tied to your topics.',m);
 const area=(p,label,val='')=>{const a=make('textarea','','',p);a.setAttribute('aria-label',label);a.placeholder='Input -> (Process) : data\n(Process) -> [Store] : save\nStudent -> Course : enrols M:N\nStudent . roll, name';a.value=val;a.style.cssText='width:100%;min-height:8rem';return a};
 const f=make('div','row','',m),T=make('select','','',f),K=make('select','','',f);T.setAttribute('aria-label','Diagram topic');K.setAttribute('aria-label','Diagram type');d.topics.forEach(t=>make('option','',t.title,T).value=t.id);['auto',...d.kinds].forEach(k=>make('option','',k,K));const mine=area(f,'New diagram');
 const status=make('p','topic-meta','',m);status.setAttribute('role','status');
 const gen=btn(f,'',async()=>{if(drawing)return;drawing=true;drawButton();status.textContent=`Generating a diagram for “${T.selectedOptions[0].text}”. This can take a minute.`;
  let r;try{r=await call('/diagram/generate',{topic:+T.value,kind:K.value})}catch(e){say('');status.textContent=e instanceof TypeError||e instanceof SyntaxError?'Could not reach the StudyLens server.':e.message;return}finally{drawing=false;drawButton()}
  if(location.hash!=='#diagrams')return say('Your diagram is saved. Open Diagrams to see it.');
  await render(v);const newest=$('main').querySelector('details');if(newest)newest.open=true;
  say([r.dropped.length&&`${r.dropped.length} unsupported connections were left out.`,r.skipped&&`${r.skipped} incomplete connections were ignored.`,r.trimmed&&`${r.trimmed} more connections were left out to stay within 40.`].filter(Boolean).join(' '))});
 gen.id='generate';drawButton();
 btn(f,'Save my own',async()=>{if(K.value==='auto')K.value='flowchart';await call('/diagram/save',{topic:+T.value,kind:K.value,text:mine.value});render(v)},true);
 d.items.forEach(x=>{const r=make('details','row','',m);make('summary','',`${x.title} · ${x.kind}`,r);const study=make('div','','',r);draw(study,x.text);const e=area(study,'Edit diagram',x.text);btn(study,'Save changes',async()=>{await call('/diagram/save',{id:x.id,topic:x.topic,kind:x.kind,text:e.value});render(v)});btn(study,'Open notes',()=>open_(x.topic));
  const del=btn(study,'Delete',async()=>{if(!del.dataset.sure){del.dataset.sure=1;return say('Press Delete again to remove this diagram.')}await call('/diagram/delete',{id:x.id});render(v)});
  const test=make('div','','',r);test.hidden=true;const a=area(test,'Reproduce diagram'),out=make('div','','',test);
  btn(r,'Reproduce from memory',()=>{study.hidden=!study.hidden;test.hidden=!study.hidden},true);
  btn(test,'Check my diagram',async()=>{const g=await call('/diagram/check',{id:x.id,answer:a.value});out.replaceChildren();make('div','score',g.score+'%',out);list_(out,'Missing components',g.missing_components);list_(out,'Missing connections',g.missing_connections);list_(out,'Reversed direction',g.reversed);list_(out,'Not in the reference',g.wrong_connections);list_(out,'Labels to fix',g.labels);list_(out,'Missing attributes',g.missing_attributes);draw(out,a.value)},true)})}

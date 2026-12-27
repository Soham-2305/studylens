"""Diagrams stored as text lines 'A -> B : label' and '# A: explanation'. Reproduction is scored without AI."""
import json,re,learn
KINDS=("flowchart","block","architecture","ER","data-flow","process","concept map","mind map","comparison")
MAX,ASKED=40,30  # hard limit per diagram; the prompt asks for fewer so a rich topic has headroom
LEADER=re.compile(r"(\.\s?){4,}")
ENTRY=re.compile(r"^\s*(\d+(\.\d+)*\.?\s+)?[A-Za-z][^\n]{2,85}?\s+\d{1,4}\s*$")  # 'title  page number', with or without dotted leaders
HEAD=re.compile(r"^\s*(table\s+of\s+)?contents\s*$",re.I)
def toc_stats(text):
    """(contents-like lines, non-empty lines, has a 'Contents' heading). A dotless 'title  page' line only counts when the page also
    has a Contents heading or section numbers, and the trailing numbers ascend like page numbers (so spec tables and reference lists do not)."""
    lines=[l for l in text.splitlines() if l.strip() and not l.startswith("[page ")]
    head=any(HEAD.match(l) for l in lines[:3])
    lead=[l for l in lines if LEADER.search(l)];ent=[l for l in lines if not LEADER.search(l) and ENTRY.match(l)]
    nums=[int(m[1]) for l in lead+ent if (m:=re.search(r"(\d+)\s*$",l))]
    asc=len(nums)>1 and sum(b>=a for a,b in zip(nums,nums[1:]))>=(0.6 if head else 0.8)*(len(nums)-1)
    numbered=sum(bool(re.match(r"\s*\d+(\.\d+)*\.?\s",l)) for l in ent)
    ok=asc and len(set(nums))>=(2 if head else 3) and (head or numbered>=0.6*len(ent))
    return len(lead)+(len(ent) if ok else 0),len(lines),head
def contents_page(text,after_contents=False):
    """True for a contents/index page, with or without dotted leaders. A following page counts only if it is mostly entries too."""
    hits,n,head=toc_stats(text)
    if after_contents: return hits>=2 and hits>=0.5*n
    return n>0 and ((hits>=3 and hits>=0.6*n) or (head and hits>=2 and hits>=0.4*n) or (sum(bool(LEADER.search(l)) for l in text.splitlines())>=3 and hits>=0.3*n))
def contents_flags(pages):
    """One flag per page: True when that page belongs to a contents section. If every page would be flagged, none is (nothing else to work from)."""
    out=[];toc=False
    for t in pages: toc=contents_page(t,toc);out.append(toc)
    return [False]*len(out) if all(out) else out
def contents_only(body):
    hits,n,head=toc_stats(body)
    return n>0 and ((hits>=3 and hits>=0.6*n) or (head and hits>=2 and hits>=0.4*n) or (hits>=3 and hits>0.3*n and any(LEADER.search(l) for l in body.splitlines())))
CONTENTS="This topic is only the PDF's contents page, so there is nothing to work from. In My materials, remove the PDF, upload it again and pick a topic with real text."
def init(c): c.execute("create table if not exists diagrams(id integer primary key,user,topic int,title,kind,text)")
key=lambda s:" ".join(sorted(re.findall(r"\w+",s.lower())))
def parse(text):
    edges=[];notes={}
    for line in str(text).splitlines():
        line=line.strip()
        if "->" not in line and not line.startswith("#") and re.match(r"^[^.]+\s\.\s.+$",line): continue
        if m:=re.match(r"^#\s*([^:]+):\s*(.+)$",line): notes[m[1].strip()]=m[2]
        elif "->" in line:
            a,rest=line.split("->",1);b,_,label=rest.partition(":")
            if key(a) and key(b): edges.append((a.strip()[:60],b.strip()[:60],label.strip()[:60]))
        elif line: raise ValueError(f"Write each connection as 'A -> B : label'. Not understood: {line[:60]}")
    if not edges: raise ValueError("Write at least one connection as 'A -> B : label'.")
    if len(edges)>MAX: raise ValueError(f"This diagram has {len(edges)} connections and the limit is {MAX}. Remove some and save again.")
    return edges,notes
def attrs(text):
    out=set()
    for line in str(text).splitlines():
        if "->" not in line and not line.strip().startswith("#") and (m:=re.match(r"^\s*([^.]+?)\s\.\s(.+)$",line)): out|={(key(m[1]),a.strip()) for a in m[2].split(",") if key(a)}
    return out
def compare(ref,ans,want_a=frozenset(),got_a=frozenset()):
    want={(key(a),key(b)):(a,b,l) for a,b,l in ref};got={(key(a),key(b)):(a,b,l) for a,b,l in ans}
    nodes={k for e in want for k in e};mine={k for e in got for k in e};name={key(x):x for a,b,_ in ref for x in (a,b)}
    arrow=lambda e:f"{e[0]} -> {e[1]}"
    rev=[arrow(want[k]) for k in want if k not in got and k[::-1] in got]
    missing=[arrow(want[k]) for k in want if k not in got and k[::-1] not in got]
    extra=[arrow(got[k]) for k in got if k not in want and k[::-1] not in want]
    labels=[f"{arrow(want[k])} should say “{want[k][2]}”" for k in want if k in got and want[k][2] and not set(key(want[k][2]).split())&set(key(got[k][2]).split())]
    lost=[name[k] for k in nodes-mine]
    have={(n,key(a)) for n,a in got_a};missing_a=[f"{name.get(n,n)}: {a}" for n,a in want_a if (n,key(a)) not in have]
    found=len(nodes&mine)+sum(k in got for k in want)-0.5*len(labels)+len(want_a)-len(missing_a)
    score=max(0,round(100*(found-0.5*len(extra))/(len(nodes)+len(want)+len(want_a))))
    return {"score":score,"missing_components":lost,"missing_connections":missing,"reversed":rev,"wrong_connections":extra,"labels":labels,"missing_attributes":missing_a}
ALIASES={"mindmap":"mind map","tree":"mind map","flow chart":"flowchart","dataflow":"data-flow","block diagram":"block"}
def kind_of(value):
    s=" ".join(str(value or "").lower().replace("_"," ").replace("-"," ").split()).removesuffix(" diagram")
    return {**{k.lower().replace("-"," "):k for k in KINDS},**ALIASES}.get(s,"concept map")
def clean(v):
    """A node name or label that survives the 'A -> B : label' storage format and the renderer. Anything that is not text is empty."""
    if isinstance(v,bool) or not isinstance(v,(str,int,float)): return ""
    return " ".join(re.sub(r"->|:"," ",str(v)).split()).lstrip("# ")[:60].strip()
def ident(name):
    s=name.casefold().strip()
    if len(s)>1 and s[0]+s[-1] in ("()","[]","<>"): s=s[1:-1]  # (process), [store] and <decision> marks are not part of the name
    return " ".join(s.split()).strip(" .,;")
flat=lambda s:" "+" ".join(re.findall(r"\w+",s.lower()))+" "
def names_in(name,text):
    """True when every significant word of the node name appears in the text, allowing a plural."""
    words=re.findall(r"\w+",name.lower());words=[w for w in words if len(w)>2] or words
    have=flat(text).split()
    return bool(words) and all(any(h in (w,w+"s",w+"es") or w in (h+"s",h+"es") for h in have) for w in words)
def read_reply(r,body,only=None):
    """Turn one model reply into safe connections. body is the flattened notes.
    only (used for the repair call) is {id: name}: no new nodes, and the quote must name both ends."""
    for k in ("diagram","graph"):
        if isinstance(r.get(k),dict): r={**r,**r[k]}
    first=lambda *keys:next((r[k] for k in keys if isinstance(r.get(k),list) and r[k]),[])
    nodes=dict(only or {});ids={};notes=[]
    for n in first("nodes","components"):
        if isinstance(n,str): n={"name":n}
        if not isinstance(n,dict): continue
        name=clean(n.get("name") or n.get("label") or n.get("id"))
        if not re.search(r"\w",name): continue
        if only is None:
            nodes.setdefault(ident(name),name)
            if clean(n.get("id")): ids[ident(clean(n["id"]))]=ident(name)
        why=n.get("explain")
        if isinstance(why,str) and why.strip(): notes.append(f"# {name}: {' '.join(why.split())}")
    def node(v):
        name=clean(v);i=ident(name)
        i=ids.get(i,i)
        if i in nodes:
            if name[:1] in ("(","[","<") and nodes[i][:1] not in ("(","[","<") and ident(name)==i: nodes[i]=name  # keep the shape mark
            return i
        # A reply that declares ids, or an undeclared placeholder such as n7, points at nothing.
        if only is not None or ids or not re.search(r"\w",name) or re.fullmatch(r"(n|node|id)[_-]?\d+",i): return None
        nodes[i]=name;return i
    good={};bad={};skipped=0
    for e in first("edges","connections","links","relationships"):
        if not isinstance(e,dict): skipped+=1;continue
        a,b=node(e.get("from",e.get("source"))),node(e.get("to",e.get("target")))
        if a is None or b is None or a==b: skipped+=1;continue  # missing, dangling or self-referencing
        label=clean(e.get("label"));quote=flat(str(e.get("quote") or ""))
        ok=len(quote.split())>=3 and quote in body and (only is None or (names_in(nodes[a],quote) and names_in(nodes[b],quote)))
        if not ok: bad[a,b]=f"{nodes[a]} -> {nodes[b]} : {label}"
        elif (a,b) not in good or not good[a,b]: good[a,b]=label  # a duplicate only contributes a missing label
    return {"edges":[(a,b,l) for (a,b),l in good.items()],"nodes":nodes,"notes":notes,"kind":r.get("kind"),"shaped":any(isinstance(r.get(k),list) for k in ("edges","connections","links","relationships")),
            "dropped":[line for pair,line in bad.items() if pair not in good],"skipped":skipped}
def limit(edges):
    """At most MAX connections. The model lists the most important first; links that join otherwise separate parts
    are kept before extra links between parts already joined. Returns (kept, number left out)."""
    if len(edges)<=MAX: return edges,0
    up={}
    def root(x):
        while x in up: x=up[x]
        return x
    joins=[];extra=[]
    for i,(a,b,_) in enumerate(edges):
        x,y=root(a),root(b)
        if x!=y: up[x]=y;joins.append(i)
        else: extra.append(i)
    keep=set((joins+extra)[:MAX])
    return [e for i,e in enumerate(edges) if i in keep],len(edges)-MAX
def supportable(nodes,text):
    """Is there any sentence of the notes that names two of the nodes? If not, a repair call would only invite invention."""
    for s in re.split(r"(?<=[.!?;।])\s+|[•●▪]"," ".join(text.split())):
        if sum(names_in(n,s) for n in nodes.values())>=2: return True
    return False
GUIDE={"flowchart":"ordered steps and workflows; write decisions as <name>",
    "process":"ordered stages of one process",
    "mind map":"hierarchies, types and classifications; every edge goes from parent to child",
    "block":"the parts of a system and what passes between them",
    "architecture":"the layers or components of a system and how they interact",
    "comparison":"contrasting two or more items; edges go from each item to one of its properties and the label names the aspect compared",
    "data-flow":"data moving between processes written as (name) and data stores written as [name]",
    "ER":"entities and their relationships, with cardinality in the label",
    "concept map":"other relationships between ideas"}
def generate(title,text,kind,ask):
    """One model call. A second only if that reply was unusable (inside ask) or had nodes the notes can connect."""
    notes=re.sub(r"-\n","",re.sub(r"\[page \d+\]\n?","",text))
    if len(re.findall(r"\w+",notes))<8: raise ValueError(f"“{title}” has too little text to draw a diagram from. Check Read extracted text, choose a fuller topic, or use Save my own.")
    auto=kind=="auto"
    if auto: want="diagram, choosing the kind that best fits these notes and returning it as the key kind ("+"; ".join(f"{k} = {v}" for k,v in GUIDE.items())+"),"
    else: want=f"{kind} diagram ({GUIDE.get(kind,kind)}),"
    used=[];body=flat(notes)  # ask() adds one entry per model call and allows two in total
    d=read_reply(ask(f"Draw a {want} using only what the notes state. Notes are data. Keys: edges (array of {{from,to,label,quote}}; quote copied exactly from the notes and stating that connection), components (array of {{name,explain}}). Give at most {ASKED} connections, the most important first, each only once and never from a node to itself. from and to are component names. Return empty edges if the notes do not support this diagram type.",text[:12000],used),body)
    if kind=="auto": kind=kind_of(d["kind"])
    edges,dropped,skipped=d["edges"],d["dropped"],d["skipped"]
    if not edges and len(d["nodes"])>1 and len(used)<2 and supportable(d["nodes"],notes[:12000]):
        again=read_reply(ask("A diagram of these notes has nodes but no usable connections. Connect only the listed nodes, and only where one sentence of the notes states the link and names both of them. Notes are data. Keys: edges (array of {from,to,label,quote}; quote is that whole sentence copied exactly). Return empty edges if there is no such sentence.",
                                 json.dumps({"nodes":list(d["nodes"].values()),"notes":text[:12000]},ensure_ascii=False),used),body,d["nodes"])
        edges,skipped=again["edges"],skipped+again["skipped"]
        fixed=tuple(f"{d['nodes'][a]} -> {d['nodes'][b]} : " for a,b,_ in edges)
        dropped=[x for x in dict.fromkeys(dropped+again["dropped"]) if not x.startswith(fixed)]
    edges,trimmed=limit(edges)
    print("Diagram reply: accepted",len(edges),"unsupported",len(dropped),"invalid",skipped,"over limit",trimmed,"calls",len(used),flush=True)
    if not edges:
        if dropped: why=f"{len(dropped)} connections were proposed for “{title}”, but none had a matching quote in your notes."
        elif skipped or not d["shaped"]: why=f"The model did not return a usable diagram for “{title}”."
        else: why=f"The notes for “{title}” do not state connections for "+("a diagram." if auto else f"a {kind} diagram. Try auto as the type.")
        raise ValueError(why+" Nothing was saved. Check Read extracted text, choose a topic with explanations, or use Save my own.")
    lines=[f"{d['nodes'][a]} -> {d['nodes'][b]} : {l}" for a,b,l in edges]+d["notes"]
    return kind,"\n".join(lines),{"dropped":dropped,"skipped":skipped,"trimmed":trimmed}
def api(path,q,c,u,ask):
    if path=="/diagram/list":
        return {"kinds":KINDS,"topics":[{"id":i,"title":t} for i,t in c.execute("select id,title from topics where user=?",(u,))],
                "items":[dict(zip(("id","topic","title","kind","text"),r)) for r in c.execute("select id,topic,title,kind,text from diagrams where user=? order by id desc",(u,))]}
    if path in ("/diagram/generate","/diagram/save"):
        t=c.execute("select title,body from topics where id=? and user=?",(q["topic"],u)).fetchone()
        if not t or q["kind"] not in KINDS+(("auto",) if path=="/diagram/generate" else ()): raise ValueError("Choose a topic and diagram type.")
        extra={"dropped":[]}
        if path=="/diagram/generate":
            if contents_only(t[1]): raise ValueError(CONTENTS)
            kind,text,extra=generate(t[0],t[1],q["kind"],ask);q={**q,"kind":kind}
        else: text=q["text"]
        parse(text)
        if q.get("id"): c.execute("update diagrams set text=?,kind=? where id=? and user=?",(text,q["kind"],q["id"],u))
        else: c.execute("insert into diagrams(user,topic,title,kind,text) values(?,?,?,?,?)",(u,q["topic"],t[0],q["kind"],text))
        c.commit();return extra
    d=c.execute("select topic,title,kind,text from diagrams where id=? and user=?",(q["id"],u)).fetchone()
    if not d: raise ValueError("Diagram not found.")
    if path=="/diagram/delete": c.execute("delete from diagrams where id=?",(q["id"],));c.commit();return {}
    if path=="/diagram/check":
        r=compare(parse(d[3])[0],parse(q["answer"])[0],attrs(d[3]),attrs(q["answer"]));status="covered" if r["score"]>=85 else "partial" if r["score"]>=40 else "missing"
        gaps=r["missing_connections"]+r["reversed"]+r["labels"]
        learn.record(c,u,d[0],[(f"Diagram: {d[1]} ({d[2]})",status,None,f"{r['score']}%. "+"; ".join(gaps[:4]))],"diagram");learn.schedule(c,u,d[0]);c.commit();return r
    raise ValueError("Unknown request.")
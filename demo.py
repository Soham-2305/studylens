"""Public demo mode: anonymous visitor identity, request limits and clearly labelled sample data.
Used only when PUBLIC_DEMO_MODE is on. No Sarvam calls."""
import collections,datetime,hashlib,json,os,re,threading,time
import learn,prep,pyq
HEADER="X-Visitor"  # a header, not a cookie: works when the page and the server are on different sites
MAX_DOCS=8;MAX_PAPERS=10;MAX_UPLOAD_MB=10;MAX_PAGES=150;MAX_SECONDS=30;MAX_DB_MB=200
LIMITS={"post":(120,600,60),"upload":(10,60,3600),"new":(20,200,3600)}  # (per address, everyone together, seconds)
_hits=collections.defaultdict(collections.deque);_guard=threading.Lock();_seeding=threading.Lock()
def allow(kind,address):
    """Sliding window. The shared ceiling still holds if someone forges their address."""
    per,total,window=LIMITS[kind];now=time.monotonic()
    with _guard:
        if len(_hits)>5000:
            for k in [k for k,q in _hits.items() if not q or q[-1]<now-3600]: del _hits[k]
        mine=_hits[kind,address];all_=_hits[kind,None]
        for q in (mine,all_):
            while q and q[0]<now-window: q.popleft()
        if len(mine)>=per or len(all_)>=total: return False
        mine.append(now);all_.append(now);return True
def user(token):
    """The visitor's private namespace, from the random token their browser made. The typed name is never used."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}",token or ""): return ""
    return "demo~"+hashlib.sha256(token.encode()).hexdigest()[:32]
def full():
    try: return os.path.getsize(os.getenv("DB","studylens.db"))>MAX_DB_MB*1_000_000
    except OSError: return False
def room(c,u,kind):
    if full(): raise ValueError("The demo is full right now. Please try again later.")
    table,most=("papers",MAX_PAPERS) if kind=="pyq" else ("docs",MAX_DOCS)
    if c.execute(f"select count(*) from {table} where user=?",(u,)).fetchone()[0]>=most:
        raise ValueError(f"The demo allows {most} {'question papers' if kind=='pyq' else 'PDFs'} per visitor. Remove one first.")
SUBJECT="Sample: Operating Systems"
NOTE="Hand-written sample for this demo, not AI output. "
# title, page text, (concept, sentence copied from the page text, keyword), sample score
TOPICS=[
 ("Sample: Process Scheduling",
  "The scheduler chooses which ready process runs on the processor next. First come first served runs processes in the order they arrive. Round robin gives every ready process a fixed time slice in turn.",
  [("Scheduler","The scheduler chooses which ready process runs on the processor next","scheduler"),
   ("First come first served","First come first served runs processes in the order they arrive","arrive"),
   ("Round robin","Round robin gives every ready process a fixed time slice in turn","time slice")],82),
 ("Sample: Deadlock",
  "A deadlock is a state in which a set of processes each wait for a resource held by another. It needs mutual exclusion, hold and wait, no preemption and circular wait. Preventing any one of these conditions prevents deadlock.",
  [("Definition","A deadlock is a state in which a set of processes each wait for a resource held by another","wait"),
   ("Four conditions","It needs mutual exclusion, hold and wait, no preemption and circular wait","circular wait"),
   ("Prevention","Preventing any one of these conditions prevents deadlock","prevention")],45),
 ("Sample: Paging",
  "Paging divides logical memory into fixed size pages and physical memory into frames of the same size. A page table maps each page to a frame. A page fault occurs when a process touches a page that is not in memory.",
  [("Pages and frames","Paging divides logical memory into fixed size pages and physical memory into frames of the same size","frames"),
   ("Page table","A page table maps each page to a frame","page table"),
   ("Page fault","A page fault occurs when a process touches a page that is not in memory","page fault")],None)]
PAPER=("[page 1]\nQ1 Explain round robin process scheduling with a time slice (5)\n"
       "Q2 State the four conditions needed for a deadlock (5)\nQ3 Explain paging and the role of the page table (10)\n")
def seed(c,u,grounded,styles):
    """Once per visitor, into that visitor's own rows. Never touches anyone else's data."""
    with _seeding:
        mark="demo-seeded|"+u
        if c.execute("select 1 from cache where key=?",(mark,)).fetchone() or full(): return
        today=datetime.date.today();before=today-datetime.timedelta(days=1)
        doc=c.execute("insert into docs(user,name,subject,pages,hash) values(?,?,?,?,?)",(u,"Sample - Operating Systems notes.pdf",SUBJECT,len(TOPICS),"sample")).lastrowid
        for page,(title,text,points,score) in enumerate(TOPICS,1):
            body=f"[page {page}]\n{text}\n"
            card=grounded({"explanation":NOTE+text,"detailed":"","definitions":[],"difficulty":"medium",
                "questions":[f"Explain {n.lower()} in your own words." for n,_,_ in points],"mnemonic":"",
                "points":[{"concept":n,"text":q+".","quote":q,"page":page,"importance":3 if not i else 2,"keyword":k} for i,(n,q,k) in enumerate(points)]},body,page)
            cards=json.dumps({f"4|5|{s}":card for s in styles})
            tid=c.execute("insert into topics(user,title,page,body,card,doc) values(?,?,?,?,?,?)",(u,title,page,body,cards,doc)).lastrowid
            if score is None: continue
            missed=[] if score>=60 else [n for n,_,_ in points[1:]]
            due=today if score<60 else today+datetime.timedelta(days=3)
            attempt=c.execute("insert into attempts(user,topic,score,missed,due,made,mistakes,detail) values(?,?,?,?,?,?,?,?)",
                (u,tid,score,"\n".join(missed),str(due),str(before),"",json.dumps({"major":0,"marks":5,"depth":0}))).lastrowid
            learn.record(c,u,tid,[(n,"missing" if n in missed else "covered",page,"Sample result, not a real answer.") for n,_,_ in points],"recall",attempt)
            learn.schedule(c,u,tid)
            if score>=60: c.execute("insert into diagrams(user,topic,title,kind,text) values(?,?,?,?,?)",
                (u,tid,title,"flowchart","Ready -> Running : dispatch\nRunning -> Ready : time slice ends\nRunning -> Waiting : needs input\nWaiting -> Ready : input done"))
        for pos,(title,_,_,_) in enumerate(TOPICS):
            c.execute("insert into syllabus(user,subject,unit,chapter,topic,page,pos,review) values(?,?,?,?,?,?,?,0)",(u,SUBJECT,"Unit 1","",title.replace("Sample: ",""),1,pos))
        pyq.upload(c,u,[PAPER.replace("[page 1]\n","")],"sample","Sample question paper 2025.pdf",SUBJECT,"2025","")
        prep.match(c,u,SUBJECT)
        c.execute("insert into cache values(?,?)",(mark,"1"));c.commit()

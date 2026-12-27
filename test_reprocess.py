# Offline tests for reprocess.py. Fixture = a database built by the OLD extraction (frozen copy below). No Sarvam calls.
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"
import sys,json,re,tempfile,sqlite3,hashlib,subprocess,contextlib,io,shutil
tmp=tempfile.mkdtemp();os.environ["DB"]=os.path.join(tmp,"fixture.db");os.environ.pop("SARVAM_API_KEY",None);sys.dont_write_bytecode=True
import app,diagram,reprocess
def live(*a,**k): raise AssertionError("a live Sarvam call was attempted")
app.sarvam=live;app.ask=live
edge=app.edge
def old_split(pages):
    kept=[];toc=False
    for t in pages:
        n=sum(bool(diagram.LEADER.search(l)) for l in t.splitlines())
        toc=n>=3 or (toc and n>=1)  # contents pages repeat every heading, so they must not become topics
        kept.append("" if toc else t)
    pages=kept if any(p.strip() for p in kept) else pages
    seen={}
    for t in pages:
        ls=[edge(l.strip()) for l in t.splitlines() if l.strip()]
        for x in set(ls[:2]+ls[-2:] if len(ls)>4 else []): seen[x]=seen.get(x,0)+1
    repeated={x for x,n in seen.items() if len(pages)>2 and n>=3 and n>len(pages)/2}
    secs=[];chapter=""
    for n,text in enumerate(pages,1):
        ls=[l.strip() for l in text.splitlines() if l.strip()]
        for i,x in enumerate(ls):
            if len(ls)>4 and (i<2 or i>=len(ls)-2) and edge(x) in repeated: continue
            ch=re.match(r"^(chapter|unit|module)\s+(\d+|[ivxl]+)\b.{0,60}$",x,re.I)
            head=ch or re.match(r"^(\d+(\.\d+)+\.?|\d+\.?(?=(\s+\S+){1,8}$))\s+[A-Z][^.]{2,60}$|^[A-Z][A-Z \-]{5,60}$",x)
            if ch: chapter=x[:50]
            if head or not secs:
                secs.append({"title":x[:70] if ch or not chapter else f"{chapter} › {x[:60]}","chapter":bool(ch),"page":n,"last":0,"body":"","size":0})
            c=secs[-1]
            if c["size"]>6000:
                c={**c,"title":c["title"].split(" (part")[0]+" (part 2)","page":n,"last":0,"body":"","size":0};secs.append(c)
            if c["last"]!=n: c["body"]+=f"[page {n}]\n";c["last"]=n
            c["body"]+=x+"\n";c["size"]+=0 if head else len(x)
    out=[];carry=None
    for c in secs:
        if carry:
            if c["chapter"] and out: out[-1][2]+=carry["body"]
            else: c={**c,"title":c["title"] if carry["chapter"] else f"{carry['title']} · {c['title']}"[:140],"page":carry["page"],"body":carry["body"]+c["body"],"size":c["size"]+carry["size"]}
            carry=None
        if c["size"]<120: carry=c
        else: out.append([c["title"],c["page"],c["body"]])
    if carry:
        if out: out[-1][2]+=carry["body"]
        elif carry["size"]>80: out.append([carry["title"],carry["page"],carry["body"]])
    return out
# ---------- fixture: what the previous version stored ----------
T=["User Interfaces in Augmented Reality","Displays for Augmented Reality","Tracking and Registration","Input Devices","Interaction Techniques","Where to Use Augmented Reality"]
def sec(i,t,pg): return f"{i} {t}\n"+f"This part explains {t.lower()} in plain words for exam preparation.\n"*3
def notes(titles,toc="dotless"):
    pages=[]
    if toc=="dotless": pages.append("Contents\n"+"\n".join(f"{i} {t} {3+2*i}" for i,t in enumerate(titles,1)))
    if toc=="numbered": pages.append("\n".join(f"{i}.1 {t} {2*i}" for i,t in enumerate(titles,1)))
    if toc=="dotted": pages.append("Contents\n"+"\n".join(f"{i} {t} . . . . . . {3+2*i}" for i,t in enumerate(titles,1)))
    return pages+[sec(i,t,0) for i,t in enumerate(titles,1)]
SPEC="Display specifications\nLatency 20\nRefresh rate 90\nResolution 1080\nField of view 110\nWeight 500\n"
REFS="References\nAzuma R. A survey of augmented reality 1997\nBillinghurst M. A survey of AR 2015\nCarmigniani J. Augmented reality technologies 2011\n"
def add_doc(c,user,subject,name,pages):
    d=c.execute("insert into docs(user,name,subject,pages,hash) values(?,?,?,?,?)",(user,name,subject,len(pages),hashlib.sha256(name.encode()).hexdigest())).lastrowid
    c.executemany("insert into topics(user,title,page,body,doc) values(?,?,?,?,?)",[(user,*x,d) for x in old_split(pages)]);return d
def build(path):
    os.environ["DB"]=path;c=app.db()
    A=add_doc(c,"soham","ARVR","AR_Development_and_Applications_Notes.pdf",notes(T))
    B=add_doc(c,"soham","ARVR","VR_Hardware_Notes.pdf",[sec(1,"Headsets",0),sec(2,"Controllers",0)+SPEC+REFS])
    C=add_doc(c,"soham","Signals","Signals_Unit1.pdf",notes(T[:4],"dotted"))
    D=add_doc(c,"soham","Maths","Maths_Unit1.pdf",notes(T[:5],"numbered"))
    E=add_doc(c,"other","ARVR","Other_Students_Notes.pdf",notes(T))
    c.execute("insert into topics(user,title,page,body,doc) values('soham','Chapter 2 › 8 Where to Use Augmented Reality 14',1,'[page 1]\n8 Where to Use Augmented Reality 14\n',?)",(A,))
    c.execute("insert into topics(user,title,page,body,doc) values('soham','4 Input Devices 9',1,'[page 1]\n4 Input Devices 9\n',?)",(A,))
    c.execute("insert into topics(user,title,page,body) values('soham','Loose topic from before PDFs were tracked',1,'[page 1]\nSome older notes that belong to no PDF record in the database.\n')")
    merged=c.execute("select id from topics where doc=? and title like 'Contents%'",(A,)).fetchone()[0]
    card=json.dumps({"4|5|acronym":{"explanation":"kept","points":[{"concept":"UI","text":"t","quote":"explains user interfaces in augmented reality in plain words","page":2,"importance":3,"keyword":"UI"}]}})
    c.execute("update topics set card=? where id=?",(card,merged))
    only=c.execute("select id from topics where title='4 Input Devices 9'").fetchone()[0];other=c.execute("select id from topics where doc=? and title like '%Headsets%' ",(B,)).fetchone()[0]
    for tid in (merged,only,other):
        c.execute("insert into attempts(user,topic,score,missed,due,made,mistakes,detail) values('soham',?,72,'UI','2026-12-30','2026-12-27','','{}')",(tid,))
        c.execute("insert into evidence(user,topic,concept,status,page,note,source,attempt,made) values('soham',?,'UI','partial',2,'n','recall',1,'2026-12-27')",(tid,))
    c.execute("insert into viva(user,topic,mode,data) values('soham',?,'basic','{}')",(merged,))
    c.execute("insert into diagrams(user,topic,title,kind,text) values('soham',?,'My own diagram','block','Tracker -> Renderer : head pose')",(merged,))
    c.execute("insert into tasks(user,subject,title,type,status,topic,why) values('soham','ARVR','Revise UI','recall','todo',?,'weak')",(merged,))
    c.commit();c.close();return dict(A=A,B=B,C=C,D=D,E=E,merged=merged,only=only,other=other)
def copy(src):
    dst=os.path.join(tmp,"copy%d.db"%len(os.listdir(tmp)));reprocess.backup_to(src,dst);return dst
def sha(p): return hashlib.sha256(open(p,"rb").read()).hexdigest()
def dump(p,skip=("reprocess_runs","reprocess_map","reprocess_docs","reprocess_keep","topics_archive")):
    c=sqlite3.connect(p);out={}
    for (t,) in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'").fetchall():
        if t not in skip: out[t]=sorted(map(repr,c.execute(f"select * from {t}").fetchall()))
    c.close();return out
def rows(p,q,*a):
    c=sqlite3.connect(p);r=c.execute(q,a).fetchall();c.close();return r
def cli(*argv,**kw):
    out=io.StringIO()
    with contextlib.redirect_stdout(out): code=reprocess.main(list(argv))
    return code,out.getvalue()
ORIG=os.path.join(tmp,"original.db");ids=build(ORIG);os.environ["DB"]=os.path.join(tmp,"unused.db")
# 0. the fixture really contains the old bug: a contents page glued onto a real topic
m=rows(ORIG,"select title,body from topics where id=?",ids["merged"])[0]
assert m[0].startswith("Contents") and "Where to Use Augmented Reality 15" in m[1] and "[page 2]" in m[1],m
assert rows(ORIG,"select count(*) from topics where doc=?",ids["C"])[0][0]==4  # the dotted contents page was already handled
before=dump(ORIG);h0=sha(ORIG);count0=len(rows(ORIG,"select 1 from topics"))
# 1. preview changes nothing and creates no files
code,text=cli("--db",ORIG)
assert code==0 and sha(ORIG)==h0 and not os.path.exists(os.path.join(tmp,"backups")) and "nothing has been changed" in text,text
c=sqlite3.connect(ORIG);P={p["doc"]:p for p in reprocess.make_plan(c)};c.close()
A=P[ids["A"]];assert A["skipped_pages"]==[1] and len(A["update"])==1 and A["update"][0]["id"]==ids["merged"] and A["update"][0]["new"].startswith("1 User Interfaces")
assert [x["id"] for x in A["archive"]]==[x["id"] for x in A["archive"]] and len(A["archive"])==1 and "Where to Use" in A["archive"][0]["title"]
assert [x["id"] for x in A["blocked"]]==[ids["only"]] and "attempts" in A["blocked"][0]["records"] and not A["add"]
assert P[ids["D"]]["status"]=="changes" and P[ids["D"]]["skipped_pages"]==[1]
for k in "BC": assert P[ids[k]]["status"]=="no change" and not P[ids[k]]["update"],P[ids[k]]  # unaffected PDFs, including ones with spec tables and reference lists
assert P[ids["E"]]["user"]=="other" and P[ids["E"]]["status"]=="changes"
c=sqlite3.connect(ORIG);assert {p["doc"] for p in reprocess.make_plan(c,user="soham")}=={ids[k] for k in "ABCD"};c.close()
assert "belong to no PDF record" in text
# 2. rehearsal (--try) never touches the original
code,text=cli("--db",ORIG,"--try")
assert code==0 and sha(ORIG)==h0 and "REHEARSAL" in text,text
reh=[f for f in os.listdir(os.path.join(tmp,"backups")) if f.startswith("rehearsal-")];assert len(reh)==1
# 3. apply on a COPY
db=copy(ORIG);plans,backup=reprocess.apply(db)
assert os.path.isfile(backup) and dump(backup)==before  # the backup is the exact pre-change state
after=dump(db)
for t in ("docs","attempts","evidence","viva","diagrams","tasks"): assert after[t]==before[t],t  # nothing lost or altered
assert rows(db,"select title,doc from topics where id=?",ids["merged"])[0][0].startswith("1 User Interfaces")  # same id, clean title
assert rows(db,"select card from topics where id=?",ids["merged"])[0][0]==rows(ORIG,"select card from topics where id=?",ids["merged"])[0][0]  # study card kept
assert rows(db,"select count(*) from attempts where topic=?",ids["merged"])[0][0]==1 and rows(db,"select count(*) from diagrams where topic=?",ids["merged"])[0][0]==1
assert not rows(db,"select 1 from topics where title like '%Where to Use Augmented Reality 14%'")  # obsolete contents heading gone from the active list
assert rows(db,"select count(*) from topics_archive")[0][0]==1 and rows(db,"select run from topics_archive limit 1")
assert rows(db,"select 1 from topics where id=?",ids["only"])  # contents topic WITH study history is kept, not deleted
assert rows(db,"select 1 from topics where title like 'Loose topic%'")  # topic with no PDF record untouched
for k in "BC": assert rows(db,"select * from topics where doc=? order by id",ids[k])==rows(ORIG,"select * from topics where doc=? order by id",ids[k])  # unaffected PDFs byte-identical
assert not any("Contents" in r[0] for r in rows(db,"select title from topics where doc in (?,?,?)",ids["A"],ids["D"],ids["E"]) )
assert rows(db,"select count(*) from reprocess_map where action='updated'")[0][0]>=3 and rows(db,"select count(*) from reprocess_docs")[0][0]==5
snap=dump(db,skip=());n_topics=len(rows(db,"select 1 from topics"))
# 4. idempotent: running again changes nothing and creates no duplicates
plans2,_=reprocess.apply(db);assert all(p["status"]=="already done" for p in plans2) and dump(db)==after and len(rows(db,"select 1 from topics"))==n_topics
plans3,_=reprocess.apply(db,force=True);assert not any(p["update"] or p["add"] or p["archive"] for p in plans3),[(p["name"],p["update"],p["add"]) for p in plans3 if p["update"] or p["add"]]
assert dump(db)==after and not rows(db,"select doc,body from topics where doc is not null group by doc,body having count(*)>1")
# 5. failure injection: any error leaves the database exactly as it was
db2=copy(ORIG);h=sha(db2);real=reprocess.check
def boom(*a): raise RuntimeError("simulated failure after the writes")
reprocess.check=boom
try: reprocess.apply(db2);raise AssertionError("expected failure")
except RuntimeError: pass
reprocess.check=real
assert dump(db2,skip=())==dump(ORIG,skip=()) and not rows(db2,"select 1 from sqlite_master where name in ('topics_archive','reprocess_map','reprocess_docs','reprocess_keep')")
assert any(f.startswith("studylens-before-reprocess") for f in os.listdir(os.path.join(os.path.dirname(db2),"backups")))
code,text=cli("--db",db2,"--apply");assert code==0 and "Backup:" in text  # and the tool still works afterwards
# 5b. post-condition guard: a plan that would lose rows is refused and rolled back
db3=copy(ORIG);real_exec=reprocess.execute
def evil(c,plans,run,backup): real_exec(c,plans,run,backup);c.execute("delete from attempts where id=1")
reprocess.execute=evil
try: reprocess.apply(db3);raise AssertionError("guard missed it")
except reprocess.Refused as e: assert "attempts" in str(e)
reprocess.execute=real_exec;assert dump(db3,skip=())==dump(ORIG,skip=())
# 6. rollback restores the exact pre-change state (and keeps the post-change state too)
f,safety=reprocess.rollback(db);assert dump(db,skip=())==dump(ORIG,skip=()) and os.path.isfile(safety) and dump(safety)==after
code,text=cli("--db",db,"--apply");assert code==0
code,text=cli("--db",db,"--rollback");assert code==0 and "Restored" in text and dump(db,skip=())==dump(ORIG,skip=())
# 7. re-extraction from the original PDF (hash checked)
from reportlab.pdfgen import canvas
def make_pdf(path,pages):
    p=canvas.Canvas(path)
    for lines in pages:
        for i,l in enumerate(lines.splitlines()): p.drawString(40,800-16*i,l)
        p.showPage()
    p.save()
pdf=os.path.join(tmp,"arvr.pdf");make_pdf(pdf,notes(T))
with open(pdf,"rb") as fh: pages=app.read_pages(fh)
dbp=os.path.join(tmp,"pdf.db");os.environ["DB"]=dbp;c=app.db()
d=c.execute("insert into docs(user,name,subject,pages,hash) values('soham','arvr.pdf','ARVR',?,?)",(len(pages),sha(pdf))).lastrowid
c.executemany("insert into topics(user,title,page,body,doc) values(?,?,?,?,?)",[("soham",*x,d) for x in old_split(pages)]);c.commit()
tid=c.execute("select id from topics where doc=? and title like 'Contents%'",(d,)).fetchone()[0];c.execute("insert into attempts(user,topic,score,missed,due,made,mistakes,detail) values('soham',?,60,'','2026-12-30','2026-12-27','','{}')",(tid,));c.commit();c.close()
os.environ["DB"]=os.path.join(tmp,"unused.db")
c=sqlite3.connect(dbp);pl=reprocess.make_plan(c,pdfs={d:pdf})[0];c.close()
assert pl["source"]=="original PDF" and pl["skipped_pages"]==[1] and pl["update"][0]["id"]==tid
other=os.path.join(tmp,"other.pdf");make_pdf(other,[sec(1,"Something else",0)*2])
c=sqlite3.connect(dbp);pl=reprocess.make_plan(c,pdfs={d:other})[0];c.close()
assert pl["status"].startswith("refused") and not pl["update"]
code,text=cli("--db",dbp,"--apply","--pdf",f"{d}={other}");assert code==0 and "refused" in text and rows(dbp,"select title from topics where id=?",tid)[0][0].startswith("Contents")
code,text=cli("--db",dbp,"--apply","--pdf",f"{d}={pdf}");assert code==0 and rows(dbp,"select title from topics where id=?",tid)[0][0].startswith("1 User Interfaces") and rows(dbp,"select count(*) from attempts where topic=?",tid)[0][0]==1
# 8. a guard against archiving most of a PDF, a missing database and Windows consoles
db4=os.path.join(tmp,"big.db");os.environ["DB"]=db4;c=app.db();add_doc(c,"soham","X","x.pdf",["Contents\n"+"\n".join(f"{i} Topic {i} {i+2}" for i in range(1,5))]);c.commit()
for i in range(1,4): c.execute("insert into topics(user,title,page,body,doc) values('soham',?,1,?,1)",(f"{i} Topic {i} {i+2}",f"[page 1]\n{i} Topic {i} {i+2}\n"))
c.commit();c.close();os.environ["DB"]=os.path.join(tmp,"unused.db")
c=sqlite3.connect(db4);pl=reprocess.make_plan(c)[0];c.close();assert pl["status"].startswith(("blocked","re-split")) or not pl["archive"],pl["status"]
assert reprocess.main(["--db",os.path.join(tmp,"nope.db")])==2
env={**os.environ,"PYTHONIOENCODING":"cp1252"};env.pop("SARVAM_API_KEY",None)
r=subprocess.run([sys.executable,"reprocess.py","--db",ORIG],capture_output=True,env=env,cwd=os.path.dirname(os.path.abspath(__file__)))
assert r.returncode==0 and b"Traceback" not in r.stderr and sha(ORIG)==h0,r.stderr[-300:]
# 9. no secrets, no network: the tool has no network or .env code, and every Sarvam entry point was booby-trapped above
src=open("reprocess.py",encoding="utf-8").read()
for bad in ("urllib","socket","requests","http.client","load_dotenv","open('.env","open(\".env","SARVAM_API_KEY"): assert bad not in src,bad
assert app.KEY=="" and os.environ["STUDYLENS_NO_DOTENV"]=="1"
assert sha(ORIG)==h0 and dump(ORIG)==before
print("All reprocess tests passed")
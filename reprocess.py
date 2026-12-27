"""Safe reprocessing of PDFs already in studylens.db after the contents-page fix.

    python reprocess.py                 preview only (changes nothing)
    python reprocess.py --try           rehearse on a COPY of the database, then show the result
    python reprocess.py --apply         back up, then apply in one transaction
    python reprocess.py --rollback      restore the newest backup (older one: --rollback FILE)

Never calls Sarvam, never reads .env, never deletes a PDF record, a diagram or a study record.
StudyLens does not keep the uploaded PDF, so pages are rebuilt from the stored topic text; if you still have the
original file, --pdf ID=PATH re-extracts from it (the file must be the same PDF: its hash is checked).
Close StudyLens before using --apply or --rollback."""
import os,sys,re,json,shutil,sqlite3,argparse,hashlib,datetime
os.environ.setdefault("STUDYLENS_NO_DOTENV","1")  # this tool never needs the API key
import app,diagram
VERSION=2  # bump when the extraction rules change again
DEPENDENTS=("attempts","evidence","viva","diagrams","tasks")  # tables whose `topic` column points at topics.id
MARK=re.compile(r"\[page (\d+)\]\n")
class Refused(Exception): pass
def say(*a): print(*a,flush=True)
def stamp(): return datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
def lines(body): return {x for x in (app.norm(l) for l in body.splitlines() if not re.fullmatch(r"\s*\[page \d+\]\s*",l)) if x}
def exists(c,name): return c.execute("select 1 from sqlite_master where name=?",(name,)).fetchone() is not None
def counts(c): return {t:c.execute(f"select count(*) from {t}").fetchone()[0] for t in ("docs","topics")+DEPENDENTS if exists(c,t)}
def backup_to(src,dst,overwrite=False):
    if os.path.exists(dst) and not overwrite: raise Refused("Refusing to overwrite an existing file: "+dst)  # a backup is never replaced
    s=sqlite3.connect(src);d=sqlite3.connect(dst)
    try: s.backup(d)
    finally: d.close();s.close()
def verify_copy(src,dst):
    a=sqlite3.connect(src);b=sqlite3.connect(dst)
    try:
        if b.execute("pragma integrity_check").fetchone()[0]!="ok": raise Refused("The backup failed its integrity check, so nothing was changed.")
        if counts(a)!=counts(b): raise Refused("The backup does not match the database, so nothing was changed.")
    finally: a.close();b.close()
def rebuild(rows,pages_hint=0):
    """Page texts rebuilt from stored topics (rows: id,title,page,body), in reading order."""
    def first(r):
        m=MARK.search(r[3]);return (int(m[1]) if m else r[2] or 0,r[0])
    got={}
    for _,_,page,body in sorted(rows,key=first):
        seg=MARK.split(body)
        for n,t in (zip(map(int,seg[1::2]),seg[2::2]) if len(seg)>1 else [(page or 1,body)]): got[n]=got.get(n,"")+t
    return [got.get(n,"") for n in range(1,max([pages_hint,*got] or [0])+1)]
def plan_doc(c,doc,pdf=None,force=False):
    did,user,name,subject,npages,digest=doc
    rows=c.execute("select id,title,page,body from topics where doc=? and user=? order by id",(did,user)).fetchall()
    known=[r for r in rows if exists(c,"reprocess_keep") and c.execute("select 1 from reprocess_keep where topic=?",(r[0],)).fetchone()]  # contents topics kept earlier because they have study records
    rows=[r for r in rows if r not in known]
    p={"doc":did,"user":user,"name":name,"subject":subject,"status":"","skipped_pages":[],"keep":0,"update":[],"add":[],"archive":[],"blocked":[],"left":[],"source":"stored topic text"}
    if exists(c,"reprocess_docs") and not force and c.execute("select 1 from reprocess_docs where doc=? and version>=?",(did,VERSION)).fetchone():
        p["status"]="already done";return p
    if not rows and not known: p["status"]="no topics";return p
    if pdf:
        if hashlib.sha256(open(pdf,"rb").read()).hexdigest()!=digest: raise Refused(f"{pdf} is not the PDF that was uploaded as '{name}' (hash differs).")
        with open(pdf,"rb") as f: pages=app.read_pages(f)
        p["source"]="original PDF"
    else: pages=rebuild(rows,npages or 0)
    flags=diagram.contents_flags(pages);p["skipped_pages"]=[n for n,f in enumerate(flags,1) if f]
    new=[{"title":t,"page":pg,"body":b,"lines":lines(b)} for t,pg,b in app.split(pages)]
    if not new: p["status"]="re-split produced no topics, left alone";return p
    old=[{"id":i,"title":t,"page":pg,"body":b,"lines":lines(b)} for i,t,pg,b in rows]
    on_contents=set().union(*[lines(pages[n-1]) for n in p["skipped_pages"]]) if p["skipped_pages"] else set()  # everything printed on contents pages
    pairs=sorted(((len(n["lines"]&o["lines"])/len(n["lines"])+0.01*(o["title"]==n["title"]),k,j) for k,o in enumerate(old) for j,n in enumerate(new) if n["lines"]),reverse=True)
    mo,mn={},{}
    for s,k,j in pairs:
        if s>=0.6 and k not in mo and j not in mn: mo[k]=j;mn[j]=k
    for k,o in enumerate(old):
        if k in mo:
            n=new[mo[k]]
            if (o["title"],o["page"],o["body"])==(n["title"],n["page"],n["body"]): p["keep"]+=1
            else: p["update"].append({"id":o["id"],"old":o["title"],"new":n["title"],"page":n["page"],"body":n["body"]})
        elif (o["lines"] and o["lines"]<=on_contents) or diagram.contents_only(o["body"]):  # its whole text is contents-page text
            have=[t for t in DEPENDENTS if exists(c,t) and c.execute(f"select 1 from {t} where topic=? and user=? limit 1",(o["id"],user)).fetchone()]
            (p["blocked"] if have else p["archive"]).append({"id":o["id"],"title":o["title"],"records":have})
        else: p["left"].append({"id":o["id"],"title":o["title"]})
    for r in known: p["blocked"].append({"id":r[0],"title":r[1],"records":[t for t in DEPENDENTS if exists(c,t) and c.execute(f"select 1 from {t} where topic=? limit 1",(r[0],)).fetchone()]})
    p["add"]=[{"title":n["title"],"page":n["page"],"body":n["body"]} for j,n in enumerate(new) if j not in mn]
    if len(p["archive"])>0.6*len(rows): p["status"]="blocked: would archive most topics (use --allow-large if that is right)";p["held"]=True
    else: p["status"]="changes" if p["update"] or p["add"] or p["archive"] else "no change"
    return p
def make_plan(c,user=None,doc=None,pdfs=None,force=False):
    q="select id,user,name,subject,pages,hash from docs where 1=1"+(" and user=?" if user else "")+(" and id=?" if doc else "");a=[x for x in (user,doc) if x]
    out=[]
    for d in c.execute(q+" order by user,subject,id",a).fetchall():
        try: out.append(plan_doc(c,d,(pdfs or {}).get(d[0]),force))
        except Refused as e: out.append({"doc":d[0],"user":d[1],"name":d[2],"subject":d[3],"status":"refused: "+str(e),"update":[],"add":[],"archive":[],"blocked":[],"left":[],"keep":0,"skipped_pages":[],"held":True})
        except Exception as e: out.append({"doc":d[0],"user":d[1],"name":d[2],"subject":d[3],"status":"error while planning ("+type(e).__name__+"), left alone","update":[],"add":[],"archive":[],"blocked":[],"left":[],"keep":0,"skipped_pages":[],"held":True})
    return out
def show(plans,orphans=0,title="PREVIEW"):
    say(f"\n== {title} ==")
    for p in plans:
        flag="  *" if p["update"] or p["add"] or p["archive"] else "   "
        say(f"{flag}[{p['user']} / {p['subject']}] {p['name']} (doc {p['doc']}): {p['status']}"+(f"  [{p['source']}]" if p.get("source") and p["status"] in ("changes","no change") else ""))
        if p["skipped_pages"]: say(f"      contents pages recognised: {p['skipped_pages']}")
        for u in p["update"][:8]: say(f"      retitle/update topic {u['id']}: {u['old'][:50]!r} -> {u['new'][:50]!r}  (history kept)")
        for a in p["archive"][:8]: say(f"      archive contents topic {a['id']}: {a['title'][:60]!r}")
        for a in p["blocked"][:8]: say(f"      KEEP contents topic {a['id']} (has {', '.join(a['records'])}): {a['title'][:50]!r}")
        for a in p["add"][:5]: say(f"      add topic: {a['title'][:60]!r}")
        for a in p["left"][:3]: say(f"      left untouched (no counterpart): {a['title'][:50]!r}")
        more=len(p["update"])+len(p["archive"])+len(p["blocked"])-24
        if more>0: say(f"      ... and more (details are saved in the log table after --apply)")
    if orphans: say(f"\n  {orphans} topic(s) belong to no PDF record and are left alone.")
    t=lambda k:sum(len(p[k]) for p in plans)
    say(f"\nSummary: {sum(p['status'] in ('changes',) for p in plans)} PDF(s) change; {t('update')} topic(s) retitled/updated in place, {t('archive')} archived, {t('add')} added, {t('blocked')} kept because they have study records.")
def applies(p): return not (p.get("held") or p["status"] in ("already done","no topics") or p["status"].startswith(("re-split","error","refused","blocked")))
def execute(c,plans,run,backup):
    c.execute("create table if not exists topics_archive(id integer primary key,user,title,page,body,card,doc,reason,run,archived)")
    c.execute("create table if not exists reprocess_runs(run primary key,ran,backup,summary)")
    c.execute("create table if not exists reprocess_map(run,doc int,old_id int,new_id int,action,old_title,new_title)")
    c.execute("create table if not exists reprocess_docs(doc primary key,version int,run)")
    c.execute("create table if not exists reprocess_keep(topic int primary key,doc int,run,reason)")
    for p in plans:
        if not applies(p): continue
        for u in p["update"]:
            c.execute("update topics set title=?,page=?,body=? where id=? and user=?",(u["new"],u["page"],u["body"],u["id"],p["user"]))  # same id: history, diagrams and cards stay attached
            c.execute("insert into reprocess_map values(?,?,?,?,?,?,?)",(run,p["doc"],u["id"],u["id"],"updated",u["old"],u["new"]))
        for a in p["archive"]:
            c.execute("insert into topics_archive select id,user,title,page,body,card,doc,'contents page',?,? from topics where id=? and user=?",(run,str(datetime.date.today()),a["id"],p["user"]))
            c.execute("delete from topics where id=? and user=?",(a["id"],p["user"]))
            c.execute("insert into reprocess_map values(?,?,?,?,?,?,?)",(run,p["doc"],a["id"],None,"archived",a["title"],None))
        for a in p["blocked"]: c.execute("insert or ignore into reprocess_keep values(?,?,?,?)",(a["id"],p["doc"],run,"contents entry kept: it has "+", ".join(a["records"])))
        for a in p["add"]:
            i=c.execute("insert into topics(user,title,page,body,doc) values(?,?,?,?,?)",(p["user"],a["title"],a["page"],a["body"],p["doc"])).lastrowid
            c.execute("insert into reprocess_map values(?,?,?,?,?,?,?)",(run,p["doc"],None,i,"added",None,a["title"]))
        c.execute("insert or replace into reprocess_docs values(?,?,?)",(p["doc"],VERSION,run))
    c.execute("insert into reprocess_runs values(?,?,?,?)",(run,str(datetime.datetime.now()),backup,json.dumps({k:sum(len(p[k]) for p in plans) for k in ("update","archive","add","blocked")})))
def check(c,before,plans):
    """Post-conditions, inside the transaction: anything off rolls everything back."""
    now=counts(c);arch=sum(len(p["archive"]) for p in plans if applies(p));add=sum(len(p["add"]) for p in plans if applies(p))
    for t in ("docs",)+DEPENDENTS:
        if t in before and now[t]!=before[t]: raise Refused(f"Row count of {t} changed ({before[t]} -> {now[t]}); rolled back.")
    if now["topics"]!=before["topics"]-arch+add: raise Refused("Topic count is not what the plan predicted; rolled back.")
    for t in DEPENDENTS:
        if exists(c,t) and c.execute(f"select count(*) from {t} where topic in (select id from topics_archive) and topic not in (select id from topics)").fetchone()[0]: raise Refused(f"An archived topic still has {t} records; rolled back.")
    if dupes(c)>before["_dupes"]: raise Refused("Duplicate topics would be created; rolled back.")
    if c.execute("pragma integrity_check").fetchone()[0]!="ok": raise Refused("Integrity check failed; rolled back.")
def dupes(c): return c.execute("select count(*) from (select doc,body from topics where doc is not null group by doc,body having count(*)>1)").fetchone()[0]
def apply(db,user=None,doc=None,pdfs=None,force=False,allow_large=False,make_backup=True,folder=None):
    """Back up, then plan and apply in ONE transaction. Returns (plans,backup path). Any error leaves the database exactly as it was."""
    run=stamp();folder=folder or os.path.join(os.path.dirname(os.path.abspath(db)),"backups");backup=None
    if make_backup:
        os.makedirs(folder,exist_ok=True);backup=os.path.join(folder,f"studylens-before-reprocess-{run}.db")
        backup_to(db,backup);verify_copy(db,backup)
    c=sqlite3.connect(db,isolation_level=None,timeout=30)
    try:
        c.execute("begin immediate")
        if "doc" not in [r[1] for r in c.execute("pragma table_info(topics)")]: raise Refused("This database has not been migrated yet. Start StudyLens once, close it, then retry.")
        plans=make_plan(c,user,doc,pdfs,force)
        if allow_large:
            for p in plans:
                if p["status"].startswith("blocked") and p["archive"]: p["status"]="changes";p.pop("held",None)
        before=counts(c);before["_dupes"]=dupes(c)
        execute(c,plans,run,backup);check(c,before,plans);c.execute("commit")
        return plans,backup
    except BaseException:
        try: c.execute("rollback")
        except sqlite3.Error: pass
        raise
    finally: c.close()
def rollback(db,file=None,folder=None):
    folder=folder or os.path.join(os.path.dirname(os.path.abspath(db)),"backups")
    if not file:
        found=sorted(f for f in os.listdir(folder) if f.startswith("studylens-before-reprocess-")) if os.path.isdir(folder) else []
        if not found: raise Refused("No backup found in "+folder)
        file=os.path.join(folder,found[-1])
    if not os.path.isfile(file): raise Refused("Backup file not found: "+file)
    b=sqlite3.connect(file)
    try:
        if b.execute("pragma integrity_check").fetchone()[0]!="ok": raise Refused("That backup is damaged; nothing was restored.")
    finally: b.close()
    safety=os.path.join(folder,f"studylens-before-rollback-{stamp()}.db");os.makedirs(folder,exist_ok=True);backup_to(db,safety)  # the current state is kept too
    backup_to(file,db,overwrite=True);c=sqlite3.connect(db)
    try: ok=c.execute("pragma integrity_check").fetchone()[0]=="ok"
    finally: c.close()
    if not ok: raise Refused("The restored database failed its integrity check. Your pre-rollback copy is "+safety)
    return file,safety
def main(argv=None):
    if hasattr(sys.stdout,"reconfigure"): sys.stdout.reconfigure(errors="replace")  # Windows consoles cannot print every character in a topic title
    ap=argparse.ArgumentParser(description="Reprocess existing PDFs after the contents-page fix. Preview by default.")
    ap.add_argument("--db",default=os.getenv("DB","studylens.db"));ap.add_argument("--user");ap.add_argument("--doc",type=int)
    ap.add_argument("--pdf",action="append",default=[],metavar="ID=PATH",help="re-extract this PDF record from its original file (hash is checked)")
    ap.add_argument("--apply",action="store_true");ap.add_argument("--try",dest="rehearse",action="store_true",help="apply to a copy of the database and leave the real one untouched")
    ap.add_argument("--rollback",nargs="?",const="latest",metavar="BACKUP");ap.add_argument("--force",action="store_true",help="re-check PDFs already reprocessed");ap.add_argument("--allow-large",action="store_true")
    a=ap.parse_args(argv)
    if not os.path.isfile(a.db): say("Database not found:",a.db);return 2
    try:
        pdfs={int(k):v for k,v in (x.split("=",1) for x in a.pdf)}
        if a.rollback:
            f,s=rollback(a.db,None if a.rollback=="latest" else a.rollback);say(f"Restored {f}.\nThe state before the rollback was saved as {s}.");return 0
        if a.apply and a.rehearse: say("Choose --apply or --try, not both.");return 2
        if a.rehearse:
            copy=os.path.join(os.path.dirname(os.path.abspath(a.db)),"backups",f"rehearsal-{stamp()}.db");os.makedirs(os.path.dirname(copy),exist_ok=True);backup_to(a.db,copy)
            plans,_=apply(copy,a.user,a.doc,pdfs,a.force,a.allow_large,make_backup=False);show(plans,title="REHEARSAL ON A COPY (your real database was not touched)")
            say(f"\nThe rehearsed copy is {copy}\nTo look at it in the browser:  $env:DB='{copy}'; python app.py   (then restart normally afterwards)\nHappy with it?  python reprocess.py --apply");return 0
        if not a.apply:
            c=sqlite3.connect(a.db);c.execute("pragma query_only=on")  # the preview cannot write, whatever happens
            try: plans=make_plan(c,a.user,a.doc,pdfs,a.force);orphans=c.execute("select count(*) from topics where doc is null").fetchone()[0]
            finally: c.close()
            show(plans,orphans,"PREVIEW (nothing has been changed)");say("\nNext: python reprocess.py --try   (rehearse on a copy)   or   python reprocess.py --apply");return 0
        plans,backup=apply(a.db,a.user,a.doc,pdfs,a.force,a.allow_large)
        show(plans,title="APPLIED");say(f"\nBackup: {backup}\nUndo with: python reprocess.py --rollback");return 0
    except (Refused,sqlite3.Error,OSError,ValueError) as e:
        say(f"\nNothing was changed. {type(e).__name__}: {e}");return 1
if __name__=="__main__": sys.exit(main())
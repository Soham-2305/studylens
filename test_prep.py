# Offline Phase 2 tests. No Sarvam calls.
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"  # tests must never pick up a real key from .env
import os,sys,tempfile,threading
os.environ["DB"]=tempfile.mktemp();os.environ.pop("SARVAM_API_KEY",None);sys.dont_write_bytecode=True
import app,pyq,prep
from reportlab.pdfgen import canvas
f=tempfile.mktemp(suffix=".pdf");p=canvas.Canvas(f)
for i,l in enumerate(["Unit 1: Design","Normalization, Keys","Unit II: Transactions","- Deadlock","- Recovery","Text Books","Some Author"]): p.drawString(40,800-20*i,l)
p.save();d=prep.draft(app.read_pages(f));assert "Author" not in d and "- Normalization [p1]" in d,d
c=app.db();c.execute("insert into papers(id,user,subject,name,year) values(1,'a','DBMS','a.pdf','2024')")
pyq.add(c,"a",1,"[page 1]\nQ1 Explain normalization (10)\nQ2 Explain deadlock with a diagram (5)\nQ3 Discuss indexing (5)")
c.execute("insert into topics(id,user,title,page,body) values(1,'a','Deadlock',4,'A deadlock occurs when')");c.execute("insert into attempts(user,topic,score,missed,due) values('a',1,40,'x','2027-01-01')");c.commit()
def j(path,user="a",**k): return app.api(path,{"user":user,**k})
def fails(*a,**k):
    try: j(*a,**k)
    except ValueError: return True
j("/prep/add",subject="DBMS",text=d);x=j("/prep/data");E={e["topic"]:e for e in x["entries"]}
assert len(E)==4 and E["Deadlock"]["unit"]=="Unit II: Transactions" and E["Deadlock"]["score"]==40
j("/prep/match",subject="DBMS");x=j("/prep/data");assert len(x["maps"])==2 and all(m["status"]=="suggested" for m in x["maps"])
a,b=x["maps"];j("/prep/map",question=a["question"],entry=a["entry"],status="rejected");j("/prep/map",question=b["question"],entry=b["entry"],status="confirmed")
j("/prep/match",subject="DBMS");assert sorted(m["status"] for m in j("/prep/data")["maps"])==["confirmed","rejected"]
assert fails("/prep/entry",user="b",id=E["Keys"]["id"]) and not j("/prep/data",user="b")["entries"]
app.ask=lambda s,u:{"maps":[{"question":999,"entry":1}]};assert fails("/prep/ai-match",subject="DBMS")
u=prep.read_instructions("I have three days. Unit 1 is completed. I haven't studied Unit 2. Focus on 5-mark and 10-mark questions. I can study four hours daily.")
assert u=={"days":3,"hours":4.0,"done_units":["1"],"focus_units":["2"],"marks":[5,10]},u
j("/prep/profile",data={"instructions":"Unit 1 is completed. 1 day. 1 hour daily.","exam":""});r=j("/prep/plan",subject="DBMS")
T=j("/prep/data")["tasks"];assert r["unscheduled"]>0 and T[0]["title"].endswith("Deadlock") and [t["type"] for t in T if t["title"].endswith("Keys")]==["Revise"]
t=T[0]["id"];j("/prep/task",action="toggle",id=t);j("/prep/task",action="add",title="Mine",subject="DBMS");j("/prep/plan",subject="DBMS")
T=j("/prep/data")["tasks"];assert [x for x in T if x["id"]==t][0]["status"]=="done" and any(x["title"]=="Mine" for x in T)
assert len({(x["entry"],x["type"]) for x in T if x["entry"]})==len([x for x in T if x["entry"]])
j("/prep/task",action="edit",id=t,title="Edited",type="Viva",minutes=10,day="2027-01-02");j("/prep/task",action="postpone",id=t)
assert [x for x in j("/prep/data")["tasks"] if x["id"]==t][0]["day"]=="2027-01-03" and j("/prep/data")["profile"]["instructions"]
assert len(j("/pyq/list")["questions"])==3
print("All Phase 2 tests passed")
try:
    from playwright.sync_api import sync_playwright
    w=sync_playwright().start();br=w.chromium.launch()
except Exception: print("Browser test skipped")
else:
    srv=app.ThreadingHTTPServer(("127.0.0.1",8767),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
    for width in (1280,390):
        g=br.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)))
        g.goto("http://127.0.0.1:8767");g.fill("#user",f"w{width}");g.press("#user","Tab");g.wait_for_timeout(500);g.click("[data-v=syllabus]")
        g.fill("[aria-label='Subject name']","OS");g.set_input_files("[aria-label='Syllabus PDF']",f);g.wait_for_timeout(800);assert "Deadlock" in g.input_value("textarea");g.click("button:text-is('Save topics')");g.wait_for_selector("h2:has-text('Unit 1')")
        g.click("summary:has-text('Keys')");g.fill("[aria-label=Topic] >> visible=true","Candidate keys");g.click("button:text-is('Save') >> visible=true");g.wait_for_selector("summary:has-text('Candidate keys')")
        g.click("[data-v=prep]");g.click("text=Generate plan");g.wait_for_selector("text=Planned");g.click("button:text-is('Complete') >> nth=0");g.wait_for_selector("#main strong:has-text('✓')");g.reload();g.wait_for_selector("#main strong:has-text('✓')")
        print(width,"browser passed; errors:",errs,"sideways:",g.evaluate("document.documentElement.scrollWidth>innerWidth"));assert not errs
    br.close();w.stop()

# Offline tests for 6.1. No Sarvam calls.
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"  # tests must never pick up a real key from .env
import os,sys,json,tempfile,threading,datetime
os.environ["DB"]=tempfile.mktemp();os.environ.pop("SARVAM_API_KEY",None);sys.dont_write_bytecode=True
import app,learn,diagram
P={"concept":"Keys","text":"A key identifies a row.","quote":"a key identifies a row","keyword":"key","importance":3,"page":1}
c=app.db()
for i,t in ((1,"Primary keys"),(2,"Indexing")): c.execute("insert into topics(id,user,title,page,body,card) values(?,'a',?,1,'x',?)",(i,t,json.dumps({"4|5|acronym":{"difficulty":"hard","points":[P]}})))
c.execute("insert into papers(id,user,subject,name,year) values(1,'a','DB','p1','2024'),(2,'a','DB','p2','2025')")
c.execute("insert into questions(id,user,paper,number,text) values(1,'a',1,'1','What uniquely identifies a tuple?'),(2,'a',2,'1','Explain the primary key')")
c.execute("insert into profiles values('a',?)",(json.dumps({"hours":"0.25"}),));c.commit()
j=lambda p,**k:app.api(p,{"user":"a",**k})
app.ask=lambda s,u:{"items":[{"id":1,"concept":"Keys","same_as":None},{"id":2,"concept":"Keys","same_as":99}]}
try: j("/pyq/group",subject="DB");raise AssertionError
except ValueError: pass
app.ask=lambda s,u:{"items":[{"id":1,"concept":"Keys","same_as":None},{"id":2,"concept":"Keys","same_as":1}]}
j("/pyq/group",subject="DB");assert j("/pyq/list")["groups"][0]["kind"]=="Same meaning (AI)"
for t in (1,2): learn.record(c,"a",t,[("Keys","missing",1,"n")],"recall");learn.schedule(c,"a",t)
c.commit();tasks=j("/learn/radar")["tasks"];assert len({t["day"] for t in tasks})==2 and "hard topic" in tasks[0]["why"],tasks
t=tasks[0];j("/prep/task",action="edit",id=t["id"],title=t["title"],type="Revise",minutes=20,day="2027-02-01",priority="99")
learn.record(c,"a",t["topic"],[("Keys","partial",1,"n")],"viva");learn.schedule(c,"a",t["topic"]);c.commit()
x=[y for y in j("/learn/radar")["tasks"] if y["id"]==t["id"]][0];assert (x["day"],x["priority"])==("2027-02-01",99) and "kept" in x["why"]
j("/learn/viva/start",topic=2,mode="question",question=1);assert j("/learn/viva/history")["sessions"][0]["title"]=="Indexing"
R="Student -> Course : enrols\nStudent . roll, name"
assert diagram.compare(diagram.parse(R)[0],diagram.parse(R)[0],diagram.attrs(R),diagram.attrs(R))["score"]==100
g=diagram.compare(diagram.parse(R)[0],diagram.parse(R)[0],diagram.attrs(R),diagram.attrs("Student . roll"));assert g["missing_attributes"]==["Student: name"] and g["score"]<100
print("All 6.1 tests passed")
try:
    from playwright.sync_api import sync_playwright
    w=sync_playwright().start();br=w.chromium.launch()
except Exception: print("Browser test skipped")
else:
    srv=app.ThreadingHTTPServer(("127.0.0.1",8772),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
    for width in (1280,390):
        g=br.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)))
        g.goto("http://127.0.0.1:8772");g.fill("#user","a");g.press("#user","Tab");g.wait_for_timeout(500);g.click("[data-v=diagrams]")
        g.fill("[aria-label='New diagram']","<Valid?> -> (Save) : yes\n(Save) -> [Records] : write\nRecords . id, name");g.click("text=Save my own");g.wait_for_timeout(800);g.click("summary >> nth=0")
        for shape in ("decision","process","store"): assert g.locator(f"[data-shape={shape}]").count()
        g.click("[data-v=viva]");g.click("summary:has-text('Past sessions')");g.click("button:text-is('Open') >> nth=0");g.wait_for_selector("text=Question 1 of 1")
        g.click("[data-v=pyq]");g.click("summary:has-text('p1')");g.click("button:text-is('Practise this question') >> visible=true");g.wait_for_selector("text=What uniquely identifies a tuple?")
        print(width,"browser passed; errors:",errs,"sideways:",g.evaluate("document.documentElement.scrollWidth>innerWidth"));assert not errs
    br.close();w.stop()

# Offline tests for radar, revision and viva. No Sarvam calls.
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"  # tests must never pick up a real key from .env
import os,sys,json,tempfile,threading,datetime
os.environ["DB"]=tempfile.mktemp();os.environ.pop("SARVAM_API_KEY",None);sys.dont_write_bytecode=True
import app
P={"concept":"Learning rate","text":"The learning rate scales each step.","quote":"scaled by the learning rate","keyword":"rate","importance":3,"page":2}
card={"explanation":"e","detailed":"","mnemonic":"","difficulty":"","definitions":[],"questions":[],"prerequisite":None,"unsupported":[],"points":[P]}
c=app.db();c.execute("insert into topics(id,user,title,page,body,card) values(1,'a','Gradient descent',2,'x',?)",(json.dumps({"4|5|acronym":card}),))
c.execute("insert into attempts(user,topic,score,missed,due,made) values('a',1,40,'Old concept','2026-12-27','2026-12-26')");c.commit()
def j(path,user="a",**k): return app.api(path,{"user":user,**k})
def fails(*a,**k):
    try: j(*a,**k)
    except ValueError: return True
states=lambda:{x["concept"]:x["state"] for x in j("/learn/radar")["items"]}
assert states()=={"Learning rate":"untested","Old concept":"missing"}
reply={"points":[{"id":0,"status":"missing"}],"errors":[],"depth":{"level":"full","note":""}}
app.ask=lambda s,u,**_:reply
j("/check",id=1,marks=5,lang="en-IN",answer="no idea at all")
t=j("/learn/radar")["tasks"];assert states()["Learning rate"]=="missing" and len(t)==1 and t[0]["day"]==str(datetime.date.today()+datetime.timedelta(days=1))
s=j("/learn/viva/start",topic=1,mode="basic",length=2);assert "Learning rate" in s["question"] and "page 2" in j("/learn/viva/hint",id=s["id"])["hint"]
app.ask=lambda s,u:{"status":"covered","evidence":"invented words here","feedback":"f","followup":"Why?"}
assert fails("/learn/viva/answer",id=s["id"],answer="it scales the step") and not j("/learn/viva/get",id=s["id"])["log"]
app.ask=lambda s,u:{"status":"covered","evidence":"scales the step","feedback":"Good","followup":"Why does that matter?"}
s=j("/learn/viva/answer",id=s["id"],answer="it scales the step");assert s["follow"] and not s["done"]
s=j("/learn/viva/answer",id=s["id"],answer="it scales the step");assert s["done"] and states()["Learning rate"]=="mastered"
assert len(j("/learn/radar")["tasks"])==1 and fails("/learn/viva/get",user="b",id=s["id"]) and not j("/learn/radar",user="b")["items"]
print("All learning tests passed")
try:
    from playwright.sync_api import sync_playwright
    w=sync_playwright().start();br=w.chromium.launch()
except Exception: print("Browser test skipped")
else:
    srv=app.ThreadingHTTPServer(("127.0.0.1",8769),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
    for width in (1280,390):
        g=br.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)))
        g.goto("http://127.0.0.1:8769");g.fill("#user","a");g.press("#user","Tab");g.wait_for_timeout(500);g.click("[data-v=radar]");g.wait_for_selector("text=Revision queue")
        g.click("summary:has-text('Old concept')");g.click("button:text-is('Viva on this topic') >> visible=true");g.click("button:text-is('Start viva')");g.click("button:text-is('Hint')");g.wait_for_selector("text=See page 2")
        for _ in range(2): g.fill("[aria-label='Viva answer']","it scales the step");g.click("button:text-is('Submit answer')");g.wait_for_timeout(700)
        g.wait_for_selector("text=Viva report");g.reload();g.wait_for_selector("text=Viva report")
        print(width,"browser passed; errors:",errs,"sideways:",g.evaluate("document.documentElement.scrollWidth>innerWidth"));assert not errs
    br.close();w.stop()

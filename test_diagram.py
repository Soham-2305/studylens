# Offline tests: diagrams, application mode, question practice and hosting safeguards.
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"  # tests must never pick up a real key from .env
import os,sys,json,base64,tempfile,threading,urllib.request as R
os.environ["DB"]=tempfile.mktemp();os.environ.pop("SARVAM_API_KEY",None);sys.dont_write_bytecode=True
import app,diagram
P={"concept":"Flow","text":"Input goes to the parser.","quote":"the input goes to the parser","keyword":"parser","importance":3,"page":1}
c=app.db();c.execute("insert into topics(id,user,title,page,body,card) values(1,'a','Compiler',1,'First the input goes to the parser. Then the parser builds a tree.',?)",(json.dumps({"4|5|acronym":{"points":[P]}}),))
c.execute("insert into questions(id,user,paper,number,text) values(7,'a',1,'1','Explain the parser')");c.commit()
j=lambda p,**k:app.api(p,{"user":"a",**k})
app.ask=lambda s,u,*_:{"edges":[{"from":"Input","to":"Parser","label":"tokens","quote":"the input goes to the parser"},{"from":"Parser","to":"Database","label":"x","quote":"nothing like this here"}]}
assert len(j("/diagram/generate",topic=1,kind="flowchart")["dropped"])==1
j("/diagram/save",topic=1,kind="block",text="Input -> Parser : tokens\nParser -> Tree : builds")
i=j("/diagram/list")["items"][0]["id"]
assert j("/diagram/check",id=i,answer="input -> parser : tokens\nParser -> Tree : builds")["score"]==100
r=j("/diagram/check",id=i,answer="Parser -> Input");assert r["reversed"] and r["missing_components"]==["Tree"] and r["score"]<50
x=j("/learn/radar");assert any(i["concept"].startswith("Diagram:") and i["state"]!="untested" for i in x["items"]) and x["tasks"]
app.ask=lambda s,u:{"scenario":"A new language.","steps":[{"point":0,"question":"What reads the input?","hints":["gentle","specific"]}]} if "scenario" in s else {"status":"covered","evidence":"the parser","feedback":"ok","followup":"More?"}
v=j("/learn/viva/start",topic=1,mode="application");assert "Scenario" in v["question"]
assert j("/learn/viva/hint",id=v["id"])["hint"].endswith("gentle") and j("/learn/viva/hint",id=v["id"])["hint"].endswith("specific")
assert j("/learn/viva/answer",id=v["id"],answer="I would use the parser")["done"]
assert j("/learn/viva/start",topic=1,mode="question",question=7)["question"]=="Explain the parser"
app.DAILY=1;app.spend()
try: app.spend();raise AssertionError
except ValueError: pass
app.DAILY=0;app.PUBLIC="demo.example";app.CODE="longsecret"
srv=app.ThreadingHTTPServer(("127.0.0.1",8771),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
auth={"Authorization":"Basic "+base64.b64encode(b"x:longsecret").decode()}
def status(path,h={}):
    try: return R.urlopen(R.Request("http://127.0.0.1:8771"+path,headers=h)).status
    except R.HTTPError as e: return e.code
assert status("/")==401 and status("/health")==200 and status("/",auth)==200
app.PUBLIC=""
print("All diagram, application and hosting tests passed")
try:
    from playwright.sync_api import sync_playwright
    w=sync_playwright().start();br=w.chromium.launch()
except Exception: print("Browser test skipped")
else:
    for width in (1280,390):
        g=br.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)))
        g.goto("http://127.0.0.1:8771");g.fill("#user","a");g.press("#user","Tab");g.wait_for_timeout(500);g.click("[data-v=diagrams]")
        g.fill("[aria-label='New diagram']","A -> B : next");g.click("text=Save my own");g.wait_for_timeout(800)
        g.click("summary >> nth=0");g.click("button:text-is('Reproduce from memory') >> visible=true");g.fill("[aria-label='Reproduce diagram'] >> visible=true","A -> B : next");g.click("button:text-is('Check my diagram') >> visible=true");g.wait_for_selector(".score >> text=100%")
        g.screenshot(path=f"/tmp/d{width}.png")
        print(width,"browser passed; errors:",errs,"sideways:",g.evaluate("document.documentElement.scrollWidth>innerWidth"));assert not errs
    br.close();w.stop()

# Offline tests with a fake model. No Sarvam calls.
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"  # tests must never pick up a real key from .env
import os,sys,json,tempfile,datetime,threading
os.environ["DB"]=tempfile.mktemp();os.environ.pop("SARVAM_API_KEY",None);sys.dont_write_bytecode=True
import app
toc="Contents\n1 Interfaces 3\n1.1 Introduction . . . . . . 3\n1.2 Displays . . . . . . 4\n1.3 Input . . . . . . 5\n"
found=app.split([toc,"1 Interfaces\n"+"Augmented reality interfaces overlay digital content on the real world. "*3])
assert [x[1] for x in found]==[2] and ". . ." not in found[0][2] and app.diagram.contents_only(toc)
# contents pages WITHOUT dotted leaders (the real ARVR case: "1 User Interfaces in Augmented Reality 3")
toc2="Contents\n"+"\n".join(f"{i} {n} {p}" for i,(n,p) in enumerate([("User Interfaces in Augmented Reality",3),("Displays for Augmented Reality",5),("Tracking and Registration",7),("Input Devices",9),("Interaction Techniques",11),("Where to Use Augmented Reality",14)],1))
real2="1 User Interfaces in Augmented Reality\n"+"Augmented reality interfaces overlay digital content on the real world and let users interact with it. "*4
prose="Augmented reality interfaces overlay digital content on the real world. Users can look at labels and 3 menus at once.\nThe headset tracks head movement and updates the view about 60 times every second.\nLatency above 20 ms makes virtual objects appear to swim, which is why tracking matters so much.\nMost systems therefore combine inertial sensors with camera based tracking for 2 reasons: speed and drift.\n"
assert app.diagram.contents_only(toc2) and not app.diagram.contents_only(prose) and not app.diagram.contents_only(real2)
f2_=app.split([toc2,real2]);assert [x[1] for x in f2_]==[2] and "Where to Use" not in f2_[0][2],f2_
assert app.split([prose*2,prose*2])  # ordinary prose pages are never mistaken for contents
assert app.split([toc2,toc2.replace("Contents","Contents (continued)"),real2])[0][1]==3  # a second contents page is skipped too
# pages that merely end in numbers are NOT contents pages
spec="Display specifications\nLatency 20\nRefresh rate 90\nResolution 1080\nField of view 110\nWeight 500\nBattery life 180\n"
refs="References\nAzuma R. A survey of augmented reality 1997\nBillinghurst M. A survey of AR 2015\nCarmigniani J. Augmented reality technologies 2011\nZhou F. Trends in augmented reality tracking 2008\n"
quiz="Practice questions\n1 Define augmented reality 5\n2 State two uses of tracking 2\n3 Explain registration error 10\n4 List display types 2\n"
for x in (spec,refs,quiz): assert not app.diagram.contents_only(x) and not any(app.diagram.contents_flags([x,x,x])),x
assert app.diagram.contents_flags([toc2,real2])==[True,False] and app.diagram.contents_flags([toc2])==[False]
from reportlab.pdfgen import canvas
def pdf(pages):
    f=tempfile.mktemp();p=canvas.Canvas(f)
    for lines in pages:
        for i,l in enumerate(lines): p.drawString(40,800-18*i,l)
        p.showPage()
    p.save();return [x.extract_text() for x in app.PdfReader(f).pages]
body="Gradient descent is an iterative method that minimises a loss function by repeated small steps."
rate="Each step moves against the gradient and is scaled by a number called the learning rate."
t=app.split(pdf([["Unit 1 Optimisation","1.1 Gradient Descent",body,body],[rate,"1.2 Momentum","Momentum adds a fraction of the previous update to the current one, which damps oscillation.","It often speeds convergence in narrow valleys of the loss surface during training."]]))
assert len(t)==2 and "[page 2]" in t[0][2] and "Unit 1" in t[1][0],t
P=lambda c,q,i,pg=1:{"concept":c,"text":c,"quote":q,"importance":i,"page":pg}
card=app.grounded({"points":[P("Iterative","an iterative method that minimises",3),P("Rate","scaled by a number called the learning rate",1,9),P("Fake","text that is not in the file",2),P("Overclaim","by repeated small steps",2)]},t[0][2],1)
assert [p["page"] for p in card["points"]]==[1,2,1] and len(card["unsupported"])==1
app.ask=lambda s,u:{"supported":[0,1]}
pts=app.verify(card)["points"];assert len(pts)==2 and len(card["unsupported"])==2
ans="It repeats updates to lower the error; step size controls movement."
def reply(a,b,errors=()):
    return {"points":[{"id":i,"status":s,"evidence":"" if s=="missing" else "lower the error"} for i,s in enumerate((a,b))],"errors":list(errors),"depth":{"level":"full","note":""}}
err=lambda sev,kind="concept":{"student_says":"step size","correction":"y","severity":sev,"type":kind}
score=lambda *a:app.grade(pts,ans,reply(*a),5)["score"]
assert score("covered","covered")==100   # complete, and equivalent wording with no keyword
assert score("covered","missing")==75 and score("missing","covered")==25  # weighting
assert score("partial","covered")==62
assert score("missing","missing")==0
assert score("covered","covered",[err("major","contradiction")])==85 and score("covered","covered",[err("minor")])==95
def rejected(r):
    try: app.grade(pts,ans,r,5)
    except ValueError: return True
good=reply("covered","covered")
for ids in ([0,0],[0,5],[0],[True,0]):
    assert rejected({**good,"points":[{"id":i,"status":"covered","evidence":"e"} for i in ids]}),ids
assert rejected({}) and rejected(reply("great","covered")) and rejected(reply("covered","covered",[{"severity":"huge"}]))
def ev(text,status="covered"):
    r=reply("covered","covered");r["points"][0]["evidence"]=text;return r
for fake_ev in ("the gradient is followed downhill","error lower","low",""): assert rejected(ev(fake_ev)),fake_ev
assert not rejected(ev("Lower the  error;  step-size"))  # punctuation, case and spacing
assert not rejected(ev("step size controls movement"))   # paraphrase of the reference, quoted from the student
assert rejected(reply("covered","covered",[{**err("major"),"student_says":"never said this"}]))
thin=lambda lv,m,n="explain why":app.grade(pts,ans,{**reply("covered","covered"),"depth":{"level":lv,"note":n}},m)["score"]
assert [thin("full",10),thin("thin",2),thin("thin",5),thin("very_thin",10)]==[100,100,95,85]
assert rejected({**reply("covered","covered"),"depth":{"level":"thin","note":""}})
for ids in ([0,0],[0,9],[True],["0"]):
    app.ask=lambda s,u:{"supported":ids}
    try: app.verify({"points":list(pts),"unsupported":[]});raise AssertionError(ids)
    except ValueError: pass
app.ask=lambda s,u:{"supported":[0]}
c2=app.verify({"points":list(pts),"unsupported":[]});assert len(c2["unsupported"])==1
assert app.grade(c2["points"],ans,{**reply("covered","covered"),"points":[{"id":0,"status":"covered","evidence":"lower the error"}]},5)["score"]==100
assert rejected(reply("covered","covered",[])) is None
today=datetime.date.today()
a=lambda s,days,due:{"score":s,"missed":"Rate","made":str(today-datetime.timedelta(days=days)),"due":str(today+datetime.timedelta(days=due)),"detail":None}
r=app.revision([a(40,5,-4),a(50,1,0)],today);assert r["status"]=="weak" and r["due"] and "repeatedly missed: Rate" in r["reasons"]
assert app.revision([a(90,9,-2),a(95,0,14)],today)["status"]=="strong"
# end to end over HTTP, plus invalid JSON from the API, user separation and repeated attempts
real_ask=app.ask
import urllib.request as R,urllib.error
srv=app.ThreadingHTTPServer(("127.0.0.1",8765),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
c=app.db();c.execute("insert into topics(user,title,page,body) values('a','T',1,?)",(t[0][2],));c.commit()
def fake(s,u,**_):
    if s.startswith("For each"): return {"supported":[0]}
    if s.startswith("Grade"): return {"points":[{"id":0,"status":"partial","evidence":"lower","feedback":"f"}],"errors":[],"depth":{"level":"thin","note":"n"},"next":"rate"}
    return {"explanation":"e","points":[P("Iterative","an iterative method that minimises",3)]}
app.ask=fake
def j(path,user="a",**d):
    try: return json.load(R.urlopen(R.Request("http://127.0.0.1:8765"+path,json.dumps({"user":user,**d}).encode())))
    except urllib.error.HTTPError as e: return json.load(e)
j("/card",id=1,marks=5)
for i in (1,2): assert j("/check",id=1,marks=5,lang="en-IN",answer="lower")["score"]==50
x=j("/list")["topics"][0];assert len(x["history"])==2 and x["due"]==str(today+datetime.timedelta(days=1))
assert not j("/list",user="b")["topics"] and "error" in j("/card",user="b",id=1,marks=5)
import importlib.util
spec=importlib.util.spec_from_file_location("fresh","app.py");f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
f.sarvam=lambda p,d:{"choices":[{"message":{"content":"{broken"}}]}
app.ask=f.ask
assert "error" in j("/check",id=1,marks=5,lang="en-IN",answer="lower") and len(j("/list")["topics"][0]["history"])==2
app.ask=lambda s,u,**_:{"points":[{"id":0,"status":"covered","evidence":"words never written"}],"errors":[],"depth":{"level":"full","note":""}}
assert "error" in j("/check",id=1,marks=5,lang="en-IN",answer="lower") and len(j("/list")["topics"][0]["history"])==2
app.ask=fake
def up(data,user="a"):
    try: return json.load(R.urlopen(R.Request("http://127.0.0.1:8765/upload",data,{"X-User":user,"X-Name":"n.pdf"})))
    except urllib.error.HTTPError as e: return json.load(e)
f1=tempfile.mktemp();p=canvas.Canvas(f1)
for i in range(1,7):
    p.drawString(40,800,f"{i}. Topic Number {i}")
    for k in range(3): p.drawString(40,780-18*k,"The same explanatory sentence repeats on every page of this file.")
    p.showPage()
p.save();raw=open(f1,"rb").read()
assert up(raw,"c")["added"]==6 and up(raw,"c")["duplicate"]=="n.pdf" and len(j("/list",user="c")["topics"])==6
assert "error" in up(b"not a pdf")
tiny=app.split(["1. Alpha Idea\n2. Beta Idea\n"+"Body text of the second idea. "*6]);assert "Alpha" in tiny[0][0] and "Beta" in tiny[0][0]
assert "error" in j("/card",id=1,marks=10,cached=True)
f2=importlib.util.module_from_spec(spec);spec.loader.exec_module(f2)  # restart
assert len(f2.api("/list",{"user":"c"})["topics"])==6 and len(f2.api("/list",{"user":"a"})["topics"][0]["history"])==2
import io
seen=[]
class Res(io.BytesIO): status=200
f2.KEY="dummy";f2.urllib.request.urlopen,real=(lambda r,timeout:seen.append(r) or Res(b"{}")),R.urlopen
for path in ("/v2/chat/completions","/translate","/text-to-speech"): f2.sarvam(path,{"model":"m"})
R.urlopen=real
assert [r.full_url for r in seen]==["https://api.sarvam.ai"+x for x in ("/v2/chat/completions","/translate","/text-to-speech")] and seen[0].get_header("Api-subscription-key")=="dummy"
print("All offline tests passed")
try:
    from playwright.sync_api import sync_playwright
    w=sync_playwright().start();b=w.chromium.launch()
except Exception as e: print("Browser test skipped:",type(e).__name__)
else:
        for width in (1280,390):
            g=b.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)))
            g.goto("http://127.0.0.1:8765");g.fill("#user","a");g.press("#user","Tab");g.wait_for_timeout(500)
            for v in ("revision","progress","library"): g.click(f"[data-v={v}]");g.wait_for_timeout(300)
            g.reload();g.wait_for_timeout(500);assert g.inner_text("#crumb")=="My materials" and g.locator("#main .row").count()
            g.click("#main .subject >> nth=0");g.click("#main >> text=Study");g.click("text=Hide notes and recall");g.wait_for_selector("textarea");g.fill("textarea","lower");g.reload();g.wait_for_selector("textarea");assert g.input_value("textarea")=="lower";g.click("text=Check my answer");g.wait_for_selector(".score")
            print(width,"browser errors:",errs,"sideways scroll:",g.evaluate("document.documentElement.scrollWidth>innerWidth"))
        b.close();w.stop()
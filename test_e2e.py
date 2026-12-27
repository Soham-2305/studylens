# One continuous student journey. Only the Sarvam network call is faked. Temporary database, no live calls.
# python test_e2e.py           exit 1 if a core stage fails; product gaps are listed
# python test_e2e.py --strict  exit 1 on gaps too
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"
import sys,io,json,wave,base64,hashlib,datetime,tempfile,threading,traceback,urllib.request as R
here=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,here);sys.dont_write_bytecode=True
def fingerprint(): return {f:hashlib.sha256(open(os.path.join(here,f),"rb").read()).hexdigest() for f in (".env","studylens.db") if os.path.exists(os.path.join(here,f))}
before=fingerprint();tmp=tempfile.mkdtemp();os.environ["DB"]=os.path.join(tmp,"e2e.db");os.environ.pop("SARVAM_API_KEY",None)
import app
from reportlab.pdfgen import canvas
real_urlopen=R.urlopen
def guard(req,*a,**k):
    assert "sarvam.ai" not in getattr(req,"full_url",str(req)),"a live Sarvam call was attempted"
    return real_urlopen(req,*a,**k)
R.urlopen=guard
S1="The scheduler selects the next ready process to run on the processor."
S2="Round robin gives every ready process a fixed time quantum in turn."
S3="A deadlock occurs when processes wait for each other in a circular chain."
pdf=os.path.join(tmp,"sample_notes.pdf");p=canvas.Canvas(pdf)
for lines in (["1. Process Scheduling",S1,S2,"Scheduling keeps the processor busy and shares it fairly between programs."],["2. Deadlock Handling",S3,"Systems may prevent, avoid or detect deadlock and then recover from it.","Removing the circular wait condition is one common prevention method."]):
    for i,l in enumerate(lines): p.drawString(40,800-18*i,l)
    p.showPage()
p.save();RAW=open(pdf,"rb").read()
b=io.BytesIO()
with wave.open(b,"wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(bytes(32000))
calls=[];graded=[]
def point(concept,text,quote): return {"concept":concept,"text":text,"quote":quote,"keyword":concept,"importance":3,"page":1}
def fake(path,d):
    calls.append(path)
    if path=="/text-to-speech": return {"audios":[base64.b64encode(b.getvalue()).decode()]}
    if path=="/speech-to-text": return {"transcript":"the scheduler selects the next ready process"}
    if path=="/translate": return {"translated_text":"the scheduler selects the next ready process and round robin uses a time quantum" if d["target_language_code"]=="en-IN" else "अनुवाद"}
    system,user=(m["content"] for m in d["messages"])
    if system.startswith("You are an exam tutor"):
        assert S1 in user and S3 not in user,"card was built from the wrong source text"
        two="2-mark" in system
        r={"explanation":"Choosing who runs next.","detailed":"More detail.","definitions":["Scheduler: picks a process."],"difficulty":"medium","questions":["What does a scheduler do?"],"mnemonic":"SR","prerequisite":None,
           "points":[point("Scheduler's role" if two else "Scheduler role","The scheduler picks the next ready process.",S1)]+([] if two else [point("Round robin","Round robin uses a fixed time quantum.",S2),point("Invented","Unsupported.","this sentence is not in the notes"),point("Overclaim","OVERCLAIM it guarantees no waiting.",S2)])}
    elif system.startswith("For each item"): r={"supported":[int(l.split(".")[0]) for l in user.splitlines() if ". CLAIM:" in l and "OVERCLAIM" not in l]}
    elif system.startswith("Grade"):
        sent=json.loads(user);graded.append(sent);good="quantum" in sent["student_answer"]
        r={"points":[{"id":0,"status":"covered","evidence":"the scheduler selects","feedback":"Role is right."},{"id":1,"status":"covered" if good else "missing","evidence":"time quantum" if good else "","feedback":"Time slices."}],
           "errors":[] if good else [{"student_says":"it runs all processes at once","correction":"One process runs on a processor at a time.","type":"concept","severity":"major"}],"depth":{"level":"full" if good else "thin","note":"" if good else "Explain time slices."},"next":"Round robin"}
    elif system.startswith("Answer the student"): r={"answer":"It picks the next process.","quote":S1}
    else: raise AssertionError("unexpected prompt: "+system[:60])
    return {"choices":[{"message":{"content":json.dumps(r)}}],"usage":{}}
app.sarvam=fake
srv=app.ThreadingHTTPServer(("127.0.0.1",0),app.H);app.H.log_message=lambda *a:None
threading.Thread(target=srv.serve_forever,daemon=True).start();URL=f"http://127.0.0.1:{srv.server_address[1]}"
def post(path,data,headers={}):
    try: return json.load(R.urlopen(R.Request(URL+path,data,headers)))
    except R.HTTPError as e: return json.load(e)
def j(path,**k): return post(path,json.dumps({"user":"asha",**k}).encode())
radar=lambda:{x["concept"]:x for x in j("/learn/radar")["items"]}
tasks=lambda:j("/learn/radar")["tasks"]
day=lambda n:str(datetime.date.today()+datetime.timedelta(days=n))
S={};gaps=[]
def gap(ok,name,expected,actual,files):
    if not ok: gaps.append((name,expected,actual,files))

def A():
    head={"X-User":"asha","X-Name":"sample_notes.pdf","X-Subject":"Operating Systems"}
    assert post("/upload",RAW,head)["added"]==2 and post("/upload",RAW,head)["duplicate"]
    data=j("/list");doc=data["docs"]
    assert len(doc)==1 and doc[0]["subject"]=="Operating Systems" and doc[0]["pages"]==2
    S["topics"]=data["topics"];S["doc"]=doc[0]["id"]
def Bt():
    t1,t2=S["topics"];assert (t1["title"],t1["page"],t2["title"],t2["page"])==("1. Process Scheduling",1,"2. Deadlock Handling",2)
    assert all(t["doc"]==S["doc"] for t in S["topics"]);S["id"]=t1["id"]
    one,two=j("/source",id=t1["id"])["text"],j("/source",id=t2["id"])["text"]
    assert S1 in one and "[page 1]" in one and S3 not in one and S3 in two and "[page 2]" in two
    assert not radar().get("Round robin") and not tasks() and all(x["state"]=="untested" for x in radar().values())
def C():
    c=j("/card",id=S["id"],marks=5)
    assert [x["concept"] for x in c["points"]]==["Scheduler role","Round robin"] and all(x["page"]==1 and x["quote"] in (S1,S2) for x in c["points"])
    assert sorted(x["concept"] for x in c["unsupported"])==["Invented","Overclaim"]
    assert c["explanation"] and c["detailed"] and c["definitions"] and c["mnemonic"] and c["questions"]
    n=len(calls);assert j("/card",id=S["id"],marks=5,cached=True)["points"]==c["points"] and len(calls)==n
    assert {x["state"] for x in radar().values()}=={"untested"} and not tasks()
def D():
    a=j("/speak",text="Choosing who runs next.");assert a["audio"] and j("/speak",text="Choosing who runs next.")["new_characters"]==0
    assert j("/speak",text="Choosing who runs next.",lang="hi-IN")["text"]=="अनुवाद"
    assert post("/stt",b"fake-audio",{"X-User":"asha","X-Lang":"en-IN","Content-Type":"audio/webm"})["transcript"]
    q=j("/ask",id=S["id"],question="What is a scheduler?",lang="en-IN");assert q["answer"] and q["quote"]==S1
def E():
    weak="the scheduler selects a process and it runs all processes at once"
    r=j("/check",id=S["id"],marks=5,lang="en-IN",answer=weak)
    assert [x["concept"] for x in r["covered"]]==["Scheduler role"] and [x["concept"] for x in r["missing"]]==["Round robin"]
    assert r["major"]==1 and r["depth"]["level"]=="thin" and (r["coverage"],r["penalty"],r["depth"]["deduction"],r["score"])==(50,15,5,30)
    assert [x["concept"] for x in graded[0]["reference"]]==["Scheduler role","Round robin"],"graded against unchecked points"
    assert [h["score"] for h in j("/list")["topics"][0]["history"]]==[30]
def F():
    x=radar()
    assert x["Scheduler role"]["state"]=="understood" and x["Round robin"]["state"]=="missing" and x["Round robin"]["page"]==1
    assert x["Round robin"]["history"][-1]["note"]=="Time slices." and any(v["state"]=="misunderstood" for v in x.values())
    assert all(v["state"]=="untested" for v in x.values() if v["topic"]!=S["id"])
    gap("action" in x["Round robin"],"No recommended next action","Each weak concept says what to do next","Only generic Revise and Viva buttons","learn.py radar(), learn.js")
def G():
    t=tasks();assert len(t)==1 and t[0]["topic"]==S["id"] and t[0]["day"]==day(1) and t[0]["priority"]>0 and "2 weak of 3" in t[0]["why"]
    tid=t[0]["id"];j("/prep/task",action="postpone",id=tid);assert tasks()[0]["day"]==day(2)
    r=j("/check",id=S["id"],marks=5,lang="hi-IN",answer="शेड्यूलर अगली प्रक्रिया चुनता है")
    assert r["score"]==100 and "time quantum" in r["english"]
    t=tasks();assert len(t)==1 and t[0]["id"]==tid and t[0]["day"]==day(2),"your postponed date was lost"
    assert radar()["Round robin"]["state"]=="understood" and [h["score"] for h in j("/list")["topics"][0]["history"]]==[30,100]
    j("/prep/task",action="toggle",id=tid);assert tasks()[0]["status"]=="done"
    j("/check",id=S["id"],marks=5,lang="en-IN",answer="the scheduler selects a process using a time quantum")
    t=tasks();assert [x["status"] for x in t if x["id"]==tid]==["done"] and sum(x["status"]=="todo" for x in t)==1,"completed task was not preserved"
    assert radar()["Round robin"]["state"]=="mastered"
    stuck=[k for k,v in radar().items() if v["state"]=="misunderstood"]
    gap(not stuck,"Corrected misconceptions never clear","Two later correct answers resolve the earlier error",f"Still shown as misunderstood: {stuck[0] if stuck else ''}","app.py /check, learn.py record() and radar()")
    done=[x for x in t if x["id"]==tid][0]
    gap("completed" in done,"No revision completion history","Completion date is stored","Only a done/todo flag","prep.py /prep/task, tasks table")
    j("/card",id=S["id"],marks=2);extra=[k for k,v in radar().items() if v["topic"]==S["id"] and v["state"]=="untested"]
    gap(not extra,"One concept is split by wording across mark lengths","2 and 5 mark cards share concept identity",f"New untested duplicate: {extra}","learn.py points(), card prompt in app.py")
def H():
    try:
        from playwright.sync_api import sync_playwright
        w=sync_playwright().start();br=w.chromium.launch()
    except Exception: return "SKIPPED (Playwright or Chromium not available)"
    for width in (1280,390):
        g=br.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)))
        g.goto(URL);g.fill("#user",f"ui{width}");g.press("#user","Tab");g.wait_for_timeout(500);g.fill("#subject","Operating Systems");g.set_input_files("#file",pdf)
        g.wait_for_selector("#topics >> text=Process Scheduling");g.wait_for_selector("#msg >> text=done")
        study=g.locator("#topics .row:has-text('Process Scheduling') >> button:text-is('Study')");study.scroll_into_view_if_needed()
        gap(not study.evaluate("b=>{const r=b.getBoundingClientRect();return !!document.elementFromPoint(r.x+r.width/2,r.y+r.height/2).closest('#uploads')}"),"Upload panel covers the Study button","Not blocked","Blocked","index.html")
        study.click();g.click(".prow button:text-is('Play')");g.wait_for_selector(".player[data-state=playing], .player[data-state=completed]")
        g.click("text=Hide notes and recall");g.fill("textarea[aria-label='Your answer']","the scheduler selects a process and it runs all processes at once");g.click("button:text-is('Check my answer')");g.wait_for_selector(".score >> text=30%")
        g.click("[data-v=radar]");g.wait_for_selector("summary:has-text('Round robin')");g.click("button:text-is('Done') >> nth=0");g.wait_for_selector("text=Completed: Revise")
        g.reload();g.wait_for_selector("text=Completed: Revise")
        assert not errs and not g.evaluate("document.documentElement.scrollWidth>innerWidth"),errs
    br.close();w.stop()

stages=[("A PDF upload",A),("B Topic organisation",Bt),("C Study card and evidence",C),("D Listen, translate, speech, ask",D),("E Recall and evaluation",E),("F Blind-Spot Radar",F),("G Revision",G),("H Browser journey",H)]
results=[];blocked=False
for name,fn in stages:
    if blocked and fn is not H: results.append((name,"BLOCKED"));continue
    try: results.append((name,fn() or "PASS"))
    except Exception:
        results.append((name,"FAIL"));blocked=True;print(traceback.format_exc().encode("ascii","replace").decode())
assert fingerprint()==before,"your .env or studylens.db changed"
for name,r in results: print(f"{name:36} {r}")
print(f"\nProduct gaps: {len(gaps)}")
for i,(n,e,a,f) in enumerate(gaps,1): print(f"{i}. {n}\n   expected: {e}\n   actual:   {a.encode('ascii','replace').decode()}\n   files:    {f}")
print("\n.env and studylens.db unchanged. No live Sarvam calls.")
sys.exit(1 if any(r in ("FAIL","BLOCKED") for _,r in results) or ("--strict" in sys.argv and gaps) else 0)

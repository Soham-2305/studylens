# Offline tests for Listen and translation. No Sarvam calls.
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"  # tests must never pick up a real key from .env
import os,sys,io,json,wave,base64,tempfile,threading
os.environ["DB"]=tempfile.mktemp();os.environ.pop("SARVAM_API_KEY",None);sys.dont_write_bytecode=True
import app
def tone(sec=30):
    b=io.BytesIO()
    with wave.open(b,"wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(bytes(16000*sec))
    return b.getvalue()
calls=[]
def fake(path,data):
    calls.append((path,data))
    return {"translated_text":"It lowers the error"} if path=="/translate" else {"audios":[base64.b64encode(tone()).decode()]}
app.sarvam=fake
long="This is a sentence about indexing. "*100
r=app.api("/speak",{"user":"a","text":long});assert len(calls)==2 and all(len(d["text"])<=2400 for _,d in calls) and r["new_characters"]>3000
assert wave.open(io.BytesIO(base64.b64decode(r["audio"]))).getnframes()==8000*60
assert app.api("/speak",{"user":"a","text":long})["new_characters"]==0 and len(calls)==2
try: app.api("/speak",{"user":"a","text":"x"*7000});raise AssertionError
except ValueError: pass
card={"explanation":"A short explanation.","detailed":"More detail here.","mnemonic":"LE","difficulty":"easy","definitions":[],"questions":[],"prerequisite":None,"unsupported":[],"points":[{"concept":"Error","text":"It lowers the error.","quote":"lowers the error","keyword":"error","importance":3,"page":1}]}
c=app.db();c.execute("insert into topics(id,user,title,page,body,card) values(1,'a','T',1,'x',?)",(json.dumps({"4|5|acronym":card}),));c.commit()
seen=[];app.ask=lambda s,u,**_:seen.append(u) or {"points":[{"id":0,"status":"covered","evidence":"lowers the error"}],"errors":[],"depth":{"level":"full","note":""}}
calls.clear()
for _ in range(2): assert app.api("/check",{"user":"a","id":1,"marks":5,"lang":"hi-IN","answer":"यह त्रुटि कम करता है"})["score"]==100
assert [p for p,_ in calls]==["/translate"] and "It lowers the error" in seen[0]
calls.clear();app.api("/check",{"user":"a","id":1,"marks":5,"lang":"en-IN","answer":"It lowers the error"});assert not calls
print("All Listen and translation tests passed")
try:
    from playwright.sync_api import sync_playwright
    w=sync_playwright().start();br=w.chromium.launch()
except Exception: print("Browser test skipped")
else:
    srv=app.ThreadingHTTPServer(("127.0.0.1",8768),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
    for width in (1280,390):
        g=br.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)))
        g.goto("http://127.0.0.1:8768");g.fill("#user","a");g.press("#user","Tab");g.wait_for_timeout(500);g.click("#topics >> button:text-is('Study')")
        state=lambda s:g.wait_for_selector(f".player[data-state={s}]");btn=lambda t:g.click(f".prow button:text-is('{t}')")
        state("idle");assert g.is_disabled(".prow button:text-is('Stop')");btn("Play");state("playing");btn("Pause");state("paused")
        g.fill("[aria-label=Seek]","12");assert "0:12" in g.inner_text(".player");btn("+10s");assert "0:22" in g.inner_text(".player");btn("Stop");state("stopped");btn("Replay");state("playing")
        g.click("text=Listen to this point");state("idle");assert "Answer point 1" in g.inner_text(".player") and g.evaluate("au===null")
        btn("Play");state("playing");g.screenshot(path=f"/tmp/player{width}.png");g.click("[data-v=progress]");g.wait_for_timeout(300);assert g.evaluate("au===null&&auUrl===null")
        print(width,"player passed; errors:",errs,"sideways:",g.evaluate("document.documentElement.scrollWidth>innerWidth"));assert not errs
    br.close();w.stop()

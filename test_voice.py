# Offline voice tests. No Sarvam calls; the browser uses Chromium's fake microphone.
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"  # tests must never pick up a real key from .env
import os,sys,io,json,wave,base64,tempfile,threading,urllib.request as R
os.environ["DB"]=tempfile.mktemp();os.environ.pop("SARVAM_API_KEY",None);sys.dont_write_bytecode=True
import app
body,kind=app.encode({"audio":b"abc","type":"audio/webm","model":"saaras:v4","mode":"transcribe","language_code":"mr-IN"})
assert kind.startswith("multipart/form-data") and b'name="file"; filename="speech.webm"' in body and b"saaras:v4" in body and b"mr-IN" in body
b=io.BytesIO()
with wave.open(b,"wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(bytes(16000*3))
calls=[]
def fake(path,d):
    calls.append(path)
    if path=="/speech-to-text": return {"transcript":"it scales the step"}
    if path=="/translate": return {"translated_text":"it scales the step" if d["target_language_code"]=="en-IN" else "अनुवादित पाठ"}
    return {"audios":[base64.b64encode(b.getvalue()).decode()]}
app.sarvam=fake
app.ask=lambda s,u:{"status":"covered","evidence":"scales the step","feedback":"Good","followup":""} if "viva" in s else {"answer":"It scales the step.","quote":"not in these notes at all"}
P={"concept":"Learning rate","text":"The learning rate scales each step.","quote":"scaled by the learning rate","keyword":"rate","importance":3,"page":1}
card={"explanation":"Simple text.","detailed":"","mnemonic":"","difficulty":"","definitions":[],"questions":[],"prerequisite":None,"unsupported":[],"points":[P]}
c=app.db();c.execute("insert into topics(id,user,title,page,body,card) values(1,'a','Gradient descent',1,'scaled by the learning rate',?)",(json.dumps({"4|5|acronym":card}),));c.commit()
assert app.transcribe("a","hi-IN","audio/webm;codecs=opus",b"x")["transcript"] and app.transcribe("a","hi-IN","audio/webm",b"x") and calls==["/speech-to-text"]
for bad in (("a","fr-FR","audio/webm",b"x"),("a","en-IN","text/html",b"x"),("a","en-IN","audio/webm",b""),("","en-IN","audio/webm",b"x")):
    try: app.transcribe(*bad);raise AssertionError(bad)
    except ValueError: pass
j=lambda p,**k:app.api(p,{"user":"a",**k})
assert j("/speak",text="Simple text.",lang="mr-IN")["text"]=="अनुवादित पाठ"
r=j("/ask",id=1,question="यह क्या है?",lang="hi-IN");assert r["quote"]=="" and r["answer"]=="अनुवादित पाठ"
s=j("/learn/viva/start",topic=1,mode="basic",length=2);s=j("/learn/viva/answer",id=s["id"],answer="यह कदम को मापता है",lang="hi-IN")
assert s["done"] and s["log"][0]["english"]=="it scales the step" and s["log"][0]["answer"].startswith("यह")
print("All voice tests passed")
try:
    from playwright.sync_api import sync_playwright
    w=sync_playwright().start();br=w.chromium.launch(args=["--use-fake-ui-for-media-stream","--use-fake-device-for-media-stream"])
except Exception: print("Browser test skipped")
else:
    srv=app.ThreadingHTTPServer(("127.0.0.1",8770),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
    for width in (1280,390):
        g=br.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)))
        g.goto("http://127.0.0.1:8770");g.fill("#user","a");g.press("#user","Tab");g.wait_for_timeout(500);g.click("#topics >> button:text-is('Study')")
        g.click("text=Hide notes and recall");g.click("button:text-is('🎤 Record')");g.wait_for_timeout(1500);g.click("button:text-is('■ Stop')");g.wait_for_selector("text=Added. Check and edit");assert "scales the step" in g.input_value("textarea")
        g.click("button:text-is('🎤 Record')");g.wait_for_timeout(500);g.click("[data-v=viva]");g.wait_for_timeout(500);assert g.evaluate("rec===null")
        g.click("button:text-is('Start viva')");g.click("button:text-is('🔊 Hear question')");g.wait_for_selector("button:text-is('Stop audio')")
        g.click("button:text-is('🎤 Record')");g.wait_for_timeout(1500);g.click("button:text-is('■ Stop')");g.wait_for_selector("text=Added. Check and edit");g.click("button:text-is('Submit answer')");g.wait_for_selector("text=Viva report")
        g.click("[data-v=home]");g.wait_for_timeout(400);g.click("#topics >> button:text-is('Study')");g.click("button:text-is('Play')");g.wait_for_selector(".player[data-state=playing]");g.click("summary:has-text('Ask about')")
        g.evaluate("()=>{navigator.mediaDevices.getUserMedia=()=>Promise.reject(new DOMException('x','NotAllowedError'))}");g.click("button:text-is('🎤 Record')");g.wait_for_selector("text=permission was denied")
        print(width,"voice flow passed; errors:",errs,"sideways:",g.evaluate("document.documentElement.scrollWidth>innerWidth"));assert not errs
    br.close();w.stop()

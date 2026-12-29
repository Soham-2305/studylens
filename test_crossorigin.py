# Real cross-origin test: the page on https://soham-2305.github.io/studylens/ and the API on
# https://studylens-public-demo.onrender.com, both resolved to this machine, so Chromium applies real CORS
# and real preflights. Nothing leaves the computer: fake keys, fake Sarvam, self-signed certificate.
import os,sys,io,json,ssl,wave,base64,shutil,tempfile,threading,subprocess
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
here=os.path.dirname(os.path.abspath(__file__));sys.dont_write_bytecode=True
PAGES,EVIL,APIHOST="soham-2305.github.io","evil.example","studylens-public-demo.onrender.com"
SITE,API=f"https://{PAGES}/studylens/",f"https://{APIHOST}"
os.environ.update(STUDYLENS_NO_DOTENV="1",PUBLIC_DEMO_MODE="1",SARVAM_API_KEY="owner-secret-key",DB=tempfile.mktemp(),RENDER_EXTERNAL_HOSTNAME=APIHOST)
for k in ("PUBLIC_HOST","FRONTEND_ORIGIN"): os.environ.pop(k,None)
ssl_tool=shutil.which("openssl") or next((p for p in (r"C:\Program Files\Git\usr\bin\openssl.exe",) if os.path.exists(p)),None)
try:
    from playwright.sync_api import sync_playwright
    from reportlab.pdfgen import canvas
except ImportError as e: print("Cross-origin test skipped:",e.name,"is not installed");sys.exit(0)
if not ssl_tool: print("Cross-origin test skipped: openssl not found");sys.exit(0)
import app
d=tempfile.mkdtemp();crt,key=os.path.join(d,"c.pem"),os.path.join(d,"k.pem")
subprocess.run([ssl_tool,"req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=test","-keyout",key,"-out",crt],check=True,capture_output=True)
w_=io.BytesIO()
with wave.open(w_,"wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b"\0\0"*800)
used=[]
class Res(io.BytesIO): status=200
def fake(r,timeout=None):
    used.append((r.full_url.rsplit("/",1)[1],r.get_header("Api-subscription-key")))
    reply={"answer":"The scheduler chooses.","quote":""}
    if b"Grade a " in r.data: reply={"points":[{"id":i,"status":"missing","evidence":"","feedback":"Not there."} for i in range(3)],"errors":[],"depth":{"level":"thin","note":""},"next":""}
    return Res(json.dumps({"choices":[{"finish_reason":"stop","message":{"content":json.dumps(reply)}}],"translated_text":"x","transcript":"spoken words","audios":[base64.b64encode(w_.getvalue()).decode()]}).encode())
app.urllib.request.urlopen=fake
log=[]
class Api(app.H):
    def log_message(s,*a): log.append((s.command,s.path,s.headers.get("Origin")))
class Static(SimpleHTTPRequestHandler):  # like GitHub Pages: the project lives only under /studylens/
    def __init__(s,*a,**k): super().__init__(*a,directory=here,**k)
    def log_message(s,*a): pass
    def translate_path(s,p): return super().translate_path(p[len("/studylens"):]) if p.startswith("/studylens/") else os.path.join(d,"missing")
def serve(handler):
    srv=ThreadingHTTPServer(("127.0.0.1",0),handler);c=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);c.load_cert_chain(crt,key)
    srv.socket=c.wrap_socket(srv.socket,server_side=True);threading.Thread(target=srv.serve_forever,daemon=True).start();return srv.server_address[1]
pages,backend=serve(Static),serve(Api)
def pdf(lines):
    f=tempfile.mktemp(suffix=".pdf");p=canvas.Canvas(f)
    for i,l in enumerate(lines): p.drawString(40,800-18*i,l)
    p.save();return f
notes=pdf(["1. Caching Basics"]+["Caching keeps recently used data close so that it can be read again quickly."]*6)
paper=pdf(["Q1 Explain caching and give one example (5)","Q2 Define a cache miss and its cost (2)"])
rules=f"MAP {PAGES}:443 127.0.0.1:{pages}, MAP {EVIL}:443 127.0.0.1:{pages}, MAP {APIHOST}:443 127.0.0.1:{backend}, MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"
with sync_playwright() as p:
    br=p.chromium.launch(env={k:v for k,v in os.environ.items() if not k.lower().endswith("_proxy")},  # every test host is local
        args=[f"--host-resolver-rules={rules}","--no-proxy-server","--ignore-certificate-errors"])
    for width in (1280,390):
        ctx=br.new_context(viewport={"width":width,"height":850},ignore_https_errors=True);g=ctx.new_page();errs=[];bad=[];posts=[]
        g.on("pageerror",lambda e:errs.append(str(e)))
        g.on("response",lambda r:r.status>=400 and r.url.startswith(("https://"+PAGES,API)) and not r.url.endswith("favicon.ico") and bad.append((r.status,r.url)))
        g.on("request",lambda r:r.method=="POST" and posts.append(r.url))
        g.goto(SITE);g.wait_for_selector("#topics >> text=Sample: Deadlock")
        assert g.evaluate("[typeof pyqView,typeof prepView,typeof learnView,typeof diagramView,typeof listenPanel,typeof mic,API]")==["function"]*6+[API]
        for v in ("library","syllabus","pyq","viva","radar","revision","progress","diagrams","home"):
            g.click(f"[data-v={v}]");g.wait_for_timeout(350)
            assert not g.evaluate("document.documentElement.scrollWidth>innerWidth"),v
        # uploads: notes (XHR), question paper (XHR), syllabus (prep.js), audio (voice.js route)
        g.set_input_files("#file",notes);g.wait_for_selector("#topics >> text=Caching Basics")
        g.click("[data-v=pyq]");g.set_input_files("[aria-label='Question papers']",paper);g.click("text=Upload papers");g.wait_for_selector("text=cache miss >> nth=0",state="attached")
        g.click("[data-v=syllabus]");g.set_input_files("[aria-label='Syllabus PDF']",notes);g.wait_for_selector("#msg >> text=Check and correct")
        g.click("#keybtn");g.fill("#keyinput","visitor-key");g.click("text=Use key");used.clear()
        stt=g.evaluate("send('/stt',{headers:{'X-Lang':'en-IN','Content-Type':'audio/webm'},body:new Blob([String(Math.random())],{type:'audio/webm'})})");assert stt=={"transcript":"spoken words"}
        # study, ask, listen, recall, viva
        g.click("[data-v=home]");g.click("#topics .row:has-text('Sample: Process') >> text=Study");g.wait_for_selector("text=Hand-written sample")
        g.click("summary:has-text('Ask about this topic')");g.fill("[aria-label='Your question']","Who chooses?");g.click("button:text-is('Ask')");g.wait_for_selector("text=The scheduler chooses.")
        g.click(".player button:text-is('Play')");g.wait_for_selector(".player[data-state=playing],.player[data-state=completed],.player[data-state=paused]")
        g.click("text=Hide notes and recall");g.fill("[aria-label='Your answer']","I do not remember");g.click("text=Check my answer");g.wait_for_selector(".score")
        g.click("[data-v=viva]");g.click("text=Start viva");g.wait_for_selector("[aria-label='Viva answer']")
        assert used and {k for _,k in used}=={"visitor-key"},used
        # identity survives a reload without any cookie; the key does not
        g.click("[data-v=home]");g.reload();g.wait_for_selector("#topics >> text=Caching Basics");assert g.evaluate("sarvamKey")=="" and ctx.cookies()==[]
        assert posts and all(u.startswith(API+"/") for u in posts),[u for u in posts if not u.startswith(API)]
        assert not errs and not bad,(errs,bad)
        other=br.new_context(ignore_https_errors=True).new_page();other.goto(SITE);other.wait_for_selector("#topics >> text=Sample: Deadlock")
        assert not other.locator("#topics >> text=Caching Basics").count()
        print(width,"cross-origin browser passed; errors:",errs,"failed requests:",bad)
        ctx.close()
    assert any(m=="OPTIONS" and o=="https://"+PAGES for m,_,o in log)  # the browser really preflighted
    g=br.new_context(ignore_https_errors=True).new_page();g.goto(f"https://{EVIL}/studylens/")
    out=g.evaluate(f"fetch('{API}/list',{{method:'POST',body:'{{}}',headers:{{'X-Visitor':'{'a'*43}'}}}}).then(r=>'read '+r.status,e=>'blocked')")
    assert out=="blocked",out;print("Another website is blocked by CORS")
    br.close()

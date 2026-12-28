# Public demo mode tests. Fake keys, fake Sarvam. No network calls to Sarvam.
import os,sys,io,json,tempfile,threading,subprocess,http.client,contextlib,time,glob,secrets,socket
here=os.path.dirname(os.path.abspath(__file__));sys.dont_write_bytecode=True
OWNER,MINE,THEIRS="owner-secret-key-000","visitor-a-key-111","visitor-b-key-222"
os.environ.update(STUDYLENS_NO_DOTENV="1",PUBLIC_DEMO_MODE="1",SARVAM_API_KEY=OWNER,DB=tempfile.mktemp())
os.environ.pop("PUBLIC_HOST",None);os.environ.pop("RENDER_EXTERNAL_HOSTNAME",None)
log=io.StringIO()
class Tee:
    def __init__(s,o): s.o=o
    def write(s,x): log.write(x)
    def flush(s): pass
real_out=sys.stdout;sys.stdout=sys.stderr=Tee(real_out)
def shown(*e):  # a failure must still be visible while output is being captured
    import traceback;traceback.print_exception(*e,file=sys.__stderr__)
sys.excepthook=shown
import app,demo
used=[]  # every key that would have left the server
class Res(io.BytesIO): status=200
def fake(r,timeout=None):
    used.append(r.get_header("Api-subscription-key"));time.sleep(0.05)
    body=json.dumps({"answer":"An answer.","quote":""})
    return Res(json.dumps({"choices":[{"finish_reason":"stop","message":{"content":body}}],"translated_text":"x","transcript":"words","audios":[""]}).encode())
app.urllib.request.urlopen=fake
c=app.db();c.execute("insert into topics(user,title,page,body) values('alice','Private notes',1,'[page 1]\nsecret')");c.commit();c.close()
srv=app.ThreadingHTTPServer(("127.0.0.1",8791),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
def req(method,path,body=None,headers={}):
    h=http.client.HTTPConnection("127.0.0.1",8791,timeout=30);h.request(method,path,body,headers);r=h.getresponse();return r.status,dict(r.getheaders()),r.read()
def visitor():
    s,h,_=req("GET","/");assert s==200 and "Set-Cookie" not in h,s
    return secrets.token_urlsafe(32)
def post(v,path,data={},key="",extra={}):
    h={"X-Visitor":v,**extra}
    if key: h["X-Sarvam-Key"]=key
    s,_,b=req("POST",path,json.dumps(data),h);return s,json.loads(b)
# 1. public access without a password
a,b=visitor(),visitor();assert a!=b
for p in ("/","/prep.js","/learn.js"): assert req("GET",p)[0]==200
assert req("GET","/demo.py")[2].startswith(b"<!doctype")  # source files are not served
assert post(a,"/status")[1]=={"ai":False,"max_mb":demo.MAX_UPLOAD_MB,"demo":True}
assert post("","/list")[0]==400 and post("short","/list")[0]==400
# CORS: exactly one foreign origin, no wildcard, no credentials
PAGES="https://soham-2305.github.io"
def pre(origin,method="POST"): return req("OPTIONS","/list",headers={"Origin":origin,"Access-Control-Request-Method":method,"Access-Control-Request-Headers":"x-visitor"})
s,h,_=pre(PAGES);assert s==204 and h["Access-Control-Allow-Origin"]==PAGES and "X-Sarvam-Key" in h["Access-Control-Allow-Headers"] and "Access-Control-Allow-Credentials" not in h
for bad in ("https://evil.example",PAGES+".evil.example","http://soham-2305.github.io",PAGES+"/studylens","null"):
    s,h,_=pre(bad);assert s==403 and "Access-Control-Allow-Origin" not in h,bad
    s,h,body=req("POST","/list",b"{}",{"Origin":bad,"X-Visitor":visitor()});assert s==400 and b"another site" in body and "Access-Control-Allow-Origin" not in h,bad
assert pre(PAGES,"DELETE")[0]==403
v=visitor();s,h,_=req("POST","/list",b"{}",{"Origin":PAGES,"X-Visitor":v});assert s==200 and h["Access-Control-Allow-Origin"]==PAGES
s,h,_=req("POST","/list",b"not json",{"Origin":PAGES,"X-Visitor":v});assert s==400 and h["Access-Control-Allow-Origin"]==PAGES  # errors stay readable
# 2. sample data, private to each visitor; the typed name is ignored
A=post(a,"/list",{"user":"alice"})[1];B=post(b,"/list",{"user":"alice"})[1]
assert len(A["topics"])==3 and all(t["title"].startswith("Sample:") for t in A["topics"]) and "Private notes" not in json.dumps(A)
assert not {t["id"] for t in A["topics"]}&{t["id"] for t in B["topics"]}
assert len(post(a,"/list")[1]["topics"])==3  # seeded once
topic=A["topics"][0]["id"]
assert len(post(a,"/card",{"id":topic,"marks":5})[1]["points"])==3
assert post(a,"/learn/radar")[1]["items"] and post(a,"/diagram/list")[1]["items"] and post(a,"/pyq/list",{"subject":""})[1]["questions"]
assert post(a,"/prep/data")[1]["entries"]
viva=post(a,"/learn/viva/start",{"topic":topic,"mode":"basic","length":2})[1]
for path,data in (("/source",{"id":topic}),("/card",{"id":topic,"marks":5}),("/learn/viva/get",{"id":viva["id"]}),("/diagram/check",{"id":post(a,"/diagram/list")[1]["items"][0]["id"],"answer":"A -> B"})):
    assert post(b,path,data)[0]==400,path
post(b,"/delete",{"doc":A["docs"][0]["id"]});assert len(post(a,"/list")[1]["topics"])==3
# 3. anonymous visitors never use the owner's key
assert app.KEY=="" and used==[]
ai=[("/card",{"id":topic,"marks":2}),("/check",{"id":topic,"marks":5,"lang":"en-IN","answer":"x y"}),("/ask",{"id":topic,"question":"why","lang":"en-IN"}),
    ("/speak",{"text":"hello","lang":"en-IN"}),("/diagram/generate",{"topic":topic,"kind":"auto"}),("/learn/viva/answer",{"id":viva["id"],"answer":"some words","lang":"en-IN"}),
    ("/learn/viva/start",{"topic":topic,"mode":"application"}),("/pyq/group",{"subject":demo.SUBJECT}),("/prep/ai-match",{"subject":demo.SUBJECT})]
for path,data in ai:
    s,r=post(a,path,data)
    assert OWNER not in json.dumps(r) and used==[],(path,s,r)
    if path!="/prep/ai-match": assert s==400 and "your own Sarvam API key" in r["error"],(path,s,r)  # ai-match may have nothing left to match
s,_,r=req("POST","/stt",b"audio",{"X-Visitor":a,"Content-Type":"audio/webm","X-Lang":"en-IN"});assert s==400 and b"your own Sarvam" in r and used==[]
# 4. a visitor's own key is used, only for that request, and never shared
post(a,"/ask",ai[2][1],key=MINE);assert used and set(used)=={MINE}
used.clear();assert "your own" in post(b,"/speak",{"text":"new words","lang":"en-IN"})[1]["error"] and used==[]
assert "your own" in post(a,"/speak",{"text":"again","lang":"en-IN"})[1]["error"] and used==[]  # not remembered
tb=B["topics"][0]["id"];seen=[];real=app.sarvam
def spy(path,data): seen.append((data.get("input") or data.get("text") or json.dumps(data.get("messages")),app.api_key()));return real(path,data)
app.sarvam=spy
jobs=[threading.Thread(target=post,args=(v,"/ask",{"id":t,"question":f"marker-{n}-{i}","lang":"en-IN"},k)) for i in range(5) for v,t,k,n in ((a,topic,MINE,"A"),(b,tb,THEIRS,"B"))]
[j.start() for j in jobs];[j.join() for j in jobs];app.sarvam=real
assert len(seen)>=10 and all(k==(MINE if "marker-A" in text else THEIRS) for text,k in seen)
assert set(used)=={MINE,THEIRS}
bad=post(a,"/speak",{"text":"bad key","lang":"en-IN"},key="has space")[1];assert "invalid" in bad["error"] and "has space" not in bad["error"]
# 5. keys are not persisted or logged
c=app.db();assert c.execute("select count(*) from usage").fetchone()[0]==0;dump="\n".join(c.iterdump());c.close()
stored=dump.encode()+open(os.environ["DB"],"rb").read()+b"".join(open(f,"rb").read() for f in glob.glob(os.path.join(here,"*.log")))
for k in (OWNER,MINE,THEIRS): assert k.encode() not in stored and k not in log.getvalue(),k
c=app.db();assert c.execute("select title,body from topics where user='alice'").fetchall()==[("Private notes","[page 1]\nsecret")];c.close()  # existing data untouched
# 6. abuse limits
demo.LIMITS["post"]=(3,1000,60);demo._hits.clear()
assert [post(a,"/status",extra={"CF-Connecting-IP":"1.1.1.1"})[0] for _ in range(4)]==[200,200,200,429]
assert post(a,"/status",extra={"CF-Connecting-IP":"2.2.2.2"})[0]==200
demo.LIMITS["post"]=(1000,2,60);demo._hits.clear()
assert [post(a,"/status",extra={"CF-Connecting-IP":f"9.9.9.{i}"})[0] for i in range(3)]==[200,200,429]  # forged addresses still hit the shared ceiling
demo.LIMITS["post"]=(1000,1000,60);demo.LIMITS["new"]=(0,0,3600);demo._hits.clear()
assert post(visitor(),"/list")[0]==429 and post(a,"/list")[0]==200
from reportlab.pdfgen import canvas
def pdf(word):
    f=tempfile.mktemp();p=canvas.Canvas(f);p.drawString(40,800,"1. "+word+" Basics")
    for i in range(6): p.drawString(40,770-18*i,word+" is explained in this sentence with enough words to read.")
    p.save();return open(f,"rb").read()
def upload(v,data): s,_,r=req("POST","/upload",data,{"X-Visitor":v,"X-User":"alice","X-Name":"mine.pdf"});return s,json.loads(r)
demo._hits.clear();s,r=upload(a,pdf("Caching"));assert s==200 and r["added"],r
assert any(d["name"]=="mine.pdf" for d in post(a,"/list")[1]["docs"])
assert not any(d["name"]=="mine.pdf" for d in post(b,"/list")[1]["docs"])
c=app.db();assert c.execute("select user from docs where name='mine.pdf'").fetchall()==[(demo.user(a),)];c.close()  # X-User ignored
demo.MAX_DOCS=2;s,r=upload(a,pdf("Hashing"));assert s==400 and "allows 2" in r["error"],r  # sample + one upload
demo.LIMITS["upload"]=(0,0,3600);demo._hits.clear();assert upload(a,b"%PDF-1.4")[0]==429
# regression: an early refusal must reach a client that is still sending its body (Windows: WinError 10053)
def late(path,headers,body):  # headers first, body afterwards, so the ordering does not depend on luck
    k=socket.create_connection(("127.0.0.1",8791),timeout=20)
    try:
        k.sendall((f"POST {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: {len(body)}\r\n"+"".join(f"{n}: {v}\r\n" for n,v in headers.items())+"\r\n").encode())
        time.sleep(0.3);k.sendall(body[:10]);time.sleep(0.05);k.sendall(body[10:]);out=b""
        while x:=k.recv(65536): out+=x
    finally: k.close()
    head,_,reply=out.partition(b"\r\n\r\n");return int(head.split()[1]),head,json.loads(reply)
foreign={"Origin":"https://evil.example","X-Visitor":a};before=app.db().execute("select count(*) from docs").fetchone()[0]
for size in (100,2_000_000):
    s,h,r=late("/list",foreign,b"x"*size);assert s==400 and "another site" in r["error"] and b"Access-Control-Allow-Origin" not in h,(s,r)
    s,h,r=late("/upload",{"X-Visitor":a},b"%PDF"+b"x"*size);assert s==429 and "Too many requests" in r["error"],(s,r)
for _ in range(20):  # and with an ordinary client, large bodies, repeatedly
    s,_,r=req("POST","/upload",b"%PDF"+b"x"*3_000_000,{"X-Visitor":a});assert s==429 and b"Too many requests" in r
    s,_,r=req("POST","/list",b"x"*900_000,foreign);assert s==400 and b"another site" in r
assert app.db().execute("select count(*) from docs").fetchone()[0]==before  # refused bodies are discarded, never processed
# a client that claims a huge body and sends nothing is answered at once and cannot hold the server for long
k=socket.create_connection(("127.0.0.1",8791),timeout=20);start=time.monotonic()
k.sendall(b"POST /upload HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: 999999999\r\n\r\n");out=b""
while x:=k.recv(65536): out+=x
assert b" 429 " in out and time.monotonic()-start<3;k.close()
srv.shutdown()
# 7. private mode still needs the password, and refuses to start without one
base={k:v for k,v in os.environ.items() if k not in ("PUBLIC_DEMO_MODE","ACCESS_CODE")}
base.update(PUBLIC_HOST="demo.example",DB=tempfile.mktemp(),PYTHONDONTWRITEBYTECODE="1")
r=subprocess.run([sys.executable,os.path.join(here,"app.py")],env=base,capture_output=True,text=True,timeout=30);assert r.returncode and "ACCESS_CODE" in r.stderr
code=f"""import sys,base64,threading,urllib.request as R,urllib.error as E
sys.path.insert(0,{here!r});import app
assert not app.DEMO and app.KEY=="{OWNER}" and app.api_key()=="{OWNER}"
s=app.ThreadingHTTPServer(("127.0.0.1",8792),app.H);threading.Thread(target=s.serve_forever,daemon=True).start()
def get(h):
    try: return R.urlopen(R.Request("http://127.0.0.1:8792/",headers=h)).status
    except E.HTTPError as e: return e.code
assert get({{}})==401
import socket,time
for size in (100,2_000_000):  # refused without a password, body still arriving: the 401 must get through
    k=socket.create_connection(("127.0.0.1",8792),timeout=20)
    k.sendall(f"POST /upload HTTP/1.1\\r\\nHost: 127.0.0.1\\r\\nContent-Length: {{size}}\\r\\n\\r\\n".encode())
    time.sleep(1.4);k.sendall(b"x"*10);time.sleep(0.05);k.sendall(b"x"*(size-10));out=b""
    while x:=k.recv(65536): out+=x
    k.close();assert out.startswith(b"HTTP/1.0 401") and b"WWW-Authenticate" in out,out[:80]
assert get({{"Authorization":"Basic "+base64.b64encode(b"a:wrong").decode()}})==401
assert get({{"Authorization":"Basic "+base64.b64encode(b"a:longsecret").decode()}})==200
def call(method,h):
    try: r=R.urlopen(R.Request("http://127.0.0.1:8792/list",b"{{}}" if method=="POST" else None,h,method=method));return r.status,r.headers,r.read()
    except E.HTTPError as e: return e.code,e.headers,e.read()
o={{"Origin":"https://soham-2305.github.io","Access-Control-Request-Method":"POST"}}
s_,h,_=call("OPTIONS",o);assert s_==501 and "Access-Control-Allow-Origin" not in h
s_,h,b=call("POST",{{**o,"Authorization":"Basic "+base64.b64encode(b"a:longsecret").decode()}});assert s_==400 and b"Unknown host" in b or b"another site" in b
assert "Access-Control-Allow-Origin" not in h
"""
r=subprocess.run([sys.executable,"-c",code],env={**base,"ACCESS_CODE":"longsecret"},capture_output=True,text=True,timeout=30);assert r.returncode==0,r.stderr
sys.stdout=sys.stderr=real_out;print("All public demo server tests passed")
# 8. browser
try:
    from playwright.sync_api import sync_playwright
    w=sync_playwright().start();br=w.chromium.launch()
except Exception as e: print("Browser test skipped:",type(e).__name__)
else:
    demo.LIMITS["new"]=(1000,1000,3600);demo._hits.clear();sys.stdout=sys.stderr=Tee(real_out)
    srv=app.ThreadingHTTPServer(("127.0.0.1",8793),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
    for width in (1280,390,320):
        ctx=br.new_context(viewport={"width":width,"height":850});g=ctx.new_page();errs=[];wide=[];g.on("pageerror",lambda e:errs.append(str(e)))
        g.route("https://fonts.googleapis.com/**",lambda r:r.fulfill(content_type="text/css",body=""))
        g.goto("http://127.0.0.1:8793");g.wait_for_selector("#topics >> text=Sample: Deadlock")
        for v in ("library","syllabus","pyq","viva","radar","revision","progress","diagrams","home"):
            g.click(f"[data-v={v}]");g.wait_for_timeout(300)
            if g.evaluate("document.documentElement.scrollWidth>innerWidth"): wide.append(v)
        g.click("#topics .row:has-text('Sample: Deadlock') >> text=Study");g.wait_for_selector("text=Hand-written sample")
        g.click("#keybtn");g.fill("#keyinput",MINE);g.click("text=Use key")
        sent=[];g.on("request",lambda r:sent.append((r.url,r.headers.get("x-sarvam-key"),r.post_data or "")))
        g.click("[data-v=home]");g.wait_for_timeout(400)
        assert sent and all(k==MINE and MINE not in body and MINE not in u for u,k,body in sent),sent
        stored=g.evaluate("JSON.stringify([{...localStorage},{...sessionStorage},document.cookie])");assert MINE not in stored and ctx.cookies()==[] and g.input_value("#keyinput")==""
        g.reload();g.wait_for_selector("#topics >> text=Sample: Deadlock");assert g.evaluate("sarvamKey")==""
        assert not errs and not wide,(width,errs,wide)
        real_out.write(f"{width} browser passed; errors: {errs} sideways: {bool(wide)}\n")
        if width in (1280,390): g.screenshot(path=os.path.join(tempfile.gettempdir(),f"demo-{width}.png"))
        ctx.close()
    br.close();w.stop();srv.shutdown()
    assert MINE not in log.getvalue()
    sys.stdout=sys.stderr=real_out

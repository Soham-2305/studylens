# Prism second opinion tests. Fake keys, fake Sarvam. No network calls to Sarvam.
import os,sys,io,json,socket,secrets,tempfile,threading,contextlib,http.client,urllib.error
OWNER,MINE="owner-secret-key-000","visitor-a-key-111"
os.environ.update(STUDYLENS_NO_DOTENV="1",PUBLIC_DEMO_MODE="1",SARVAM_API_KEY=OWNER,DB=tempfile.mktemp())
os.environ.pop("PUBLIC_HOST",None);os.environ.pop("RENDER_EXTERNAL_HOSTNAME",None);sys.dont_write_bytecode=True
import app,prism

calls=[];mode={"reply":None,"fail":None}
class Res(io.BytesIO): status=200
def good(n,statuses=None,sure=0.9,wrong=0.05):
    statuses=statuses or ["covered"]*n
    a={f"point{i}":{"type":"choice","choice":s,"confidence":sure,"probabilities":{s:sure}} for i,s in enumerate(statuses)}
    a["wrong"]={"type":"noul","noul":wrong}
    return {"model":"sarvam-prism","answers":a,"usage":{"input_tokens":100,"output_tokens":0}}
def fake(r,timeout=None):
    calls.append((r.full_url.split("api.sarvam.ai")[1],r.get_header("Api-subscription-key"),json.loads(r.data) if r.data[:1]==b"{" else None,timeout))
    if mode["fail"]: raise mode["fail"]
    if r.full_url.endswith("/v2/systemone"):
        v=mode["reply"];return Res(v if isinstance(v,bytes) else json.dumps(v).encode())
    grade={"points":[{"id":0,"status":"covered","evidence":"the scheduler chooses","feedback":"ok"},{"id":1,"status":"missing","evidence":"","feedback":"no"},{"id":2,"status":"missing","evidence":"","feedback":"no"}],"errors":[],"depth":{"level":"full","note":""},"next":""}
    return Res(json.dumps({"choices":[{"finish_reason":"stop","message":{"content":json.dumps(grade)}}]}).encode())
app.urllib.request.urlopen=fake

# ---- prism.py on its own ----
P=[{"concept":f"c{i}","text":f"text {i}"} for i in range(3)]
def run(reply,graded=("covered","partial","missing"),errors=False):
    sent=[]
    def sarvam(path,data,timeout): sent.append((path,data,timeout));return reply
    return prism.opinion(P,list(graded),errors,"my answer",sarvam),sent
d,sent=run(good(3,["covered","partial","missing"]))
path,body,timeout=sent[0]
assert path=="/v2/systemone" and timeout==70 and set(body)=={"model","state","questions"} and body["model"]=="sarvam-prism"
assert body["state"]["student_answer"]=="my answer" and set(body["questions"])=={"point0","point1","point2","wrong"}
assert all(set(q)<={"type","instructions","criteria"} for q in body["questions"].values())  # other keys get HTTP 422
assert body["questions"]["point0"]["type"]=="choice" and body["questions"]["wrong"]["type"]=="noul"
assert [r["state"] for r in d["points"]]==["agree"]*3 and d["wrong"]=={"probability":0.05,"grade":False,"answer":False,"state":"agree"} and d["disagreements"]==0
print("PASS successful response parsing and request shape")
for p,said,state in ((0,False,"agree"),(0.3,False,"agree"),(0.31,None,"unsure"),(0.69,None,"unsure"),(0.7,True,"disagree"),(1,True,"disagree")):
    w=run(good(3,wrong=p))[0]["wrong"];assert (w["probability"],w["answer"],w["state"])==(p,said,state),(p,w)
assert run(good(3,wrong=0.9),errors=True)[0]["wrong"]["state"]=="agree" and run(good(3,wrong=0.1),errors=True)[0]["wrong"]["state"]=="disagree"
print("PASS yes/no and probability fields")
d=run(good(3,["missing"]*3,sure=0.59,wrong=0.5))[0]
assert [r["state"] for r in d["points"]]==["unsure"]*3 and d["unsure"]==4 and d["disagreements"]==0
assert run(good(3,["missing"]*3,sure=0.6))[0]["disagreements"]==2
print("PASS low confidence is never a disagreement")
d=run(good(3,["missing","partial","contradicted"]))[0]
assert [r["state"] for r in d["points"]]==["disagree","agree","disagree"] and d["disagreements"]==2
print("PASS disagreement with the 105B grading")
def refused(reply):
    try: run(reply)
    except ValueError as e: return str(e)==prism.BAD
    return False
for reply in (None,[],"text",{},{"answers":None},{"answers":[]},{"answers":{}},{"answers":{"other":{}}}): assert refused(reply),reply
for broken in (None,7,{},{"type":"noul","noul":0.5},{"type":"choice","choice":"maybe","confidence":0.9,"probabilities":{"covered":1}},
               {"type":"choice","choice":["covered"],"confidence":0.9,"probabilities":{"covered":1}},{"type":"choice","choice":"covered","confidence":True,"probabilities":{"covered":1}},
               {"type":"choice","choice":"covered","confidence":2,"probabilities":{"covered":1}},{"type":"choice","choice":"covered","confidence":float("nan"),"probabilities":{"covered":1}},
               {"type":"choice","choice":"covered","confidence":0.9},{"type":"choice","choice":"covered","confidence":0.9,"probabilities":{"covered":"x"}}):
    r=good(3);r["answers"]["point1"]=broken;d=run(r)[0]
    assert d["points"][1]["state"]=="unavailable" and d["points"][1]["prism"] is None and d["unavailable"]==1,broken
for broken in (None,{"type":"noul"},{"type":"noul","noul":"yes"},{"type":"noul","noul":-0.1},{"type":"choice","noul":0.5}):
    r=good(3);r["answers"]["wrong"]=broken;assert run(r)[0]["wrong"]["state"]=="unavailable",broken
print("PASS malformed and incomplete responses")

# ---- through the real server, in public demo mode ----
srv=app.ThreadingHTTPServer(("127.0.0.1",8793),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
log=io.StringIO()
def post(v,path,data={},key=""):
    h={"X-Visitor":v}
    if key: h["X-Sarvam-Key"]=key
    c=http.client.HTTPConnection("127.0.0.1",8793,timeout=30)
    c.request("POST",path,json.dumps(data),h);r=c.getresponse();return r.status,json.loads(r.read())
def snapshot():
    c=app.db()
    rows={t:c.execute(f"select * from {t} order by rowid").fetchall() for t, in c.execute("select name from sqlite_master where type='table'").fetchall()}
    c.close();return rows
a,b=secrets.token_urlsafe(32),secrets.token_urlsafe(32)
with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
    topic=post(a,"/list")[1]["topics"][0]["id"];post(b,"/list")
    s,res=post(a,"/check",{"id":topic,"marks":5,"lang":"en-IN","answer":"I think the scheduler chooses a process"},MINE);assert s==200,res
    status={p["text"]:k for k in ("covered","partial","missing") for p in res[k]}
    ask={"id":topic,"marks":5,"answer":res["english"],"errors":False,"graded":[{"text":p["text"],"status":status[p["text"]]} for p in res["model"]]}
    before=snapshot();history=post(a,"/list")[1]["topics"]
    calls.clear();mode["reply"]=good(3,["covered","covered","missing"])
    s,d=post(a,"/second-opinion",ask,MINE);assert s==200 and d["disagreements"]==1,(s,d)
    assert [(c[0],c[1],c[3]) for c in calls]==[("/v2/systemone",MINE,70)]  # one call, the visitor's key, no 105B or translate
    assert snapshot()==before and post(a,"/list")[1]["topics"]==history
    print("PASS one Prism call; every database table, score and history unchanged",file=sys.__stdout__)

    calls.clear()
    s,d=post(a,"/second-opinion",ask);assert s==400 and "your own Sarvam API key" in d["error"] and not calls  # not remembered, owner's key never used
    s,d=post(b,"/second-opinion",ask,"visitor-b-key");assert s==400 and d["error"]=="Topic not found." and not calls
    s,d=post("","/second-opinion",ask,MINE);assert s==400 and not calls
    print("PASS visitor and key isolation",file=sys.__stdout__)

    for bad in ({**ask,"answer":""},{**ask,"answer":7},{**ask,"answer":"x"*12001},{**ask,"graded":ask["graded"][:2]},{**ask,"graded":None},
                {**ask,"graded":[{**g,"status":"great"} for g in ask["graded"]]},{**ask,"graded":[{**g,"text":"changed"} for g in ask["graded"]]},{**ask,"marks":10},{**ask,"marks":3}):
        s,d=post(a,"/second-opinion",bad,MINE);assert s==400 and d["error"] and not calls,(bad,d)
    print("PASS bad or stale requests are refused without a Sarvam call",file=sys.__stdout__)

    def http_error(code,name): return urllib.error.HTTPError("u",code,"m",{},io.BytesIO(json.dumps({"error":{"code":name}}).encode()))
    for fail,word in ((socket.timeout("timed out"),"timed out"),(urllib.error.URLError("down"),"Could not reach"),(http_error(503,"model_overloaded"),"temporarily unavailable"),
                      (http_error(429,"rate_limit"),"limit reached"),(http_error(401,"invalid_api_key"),"rejected your API key"),(http_error(402,"insufficient_quota_error"),"credits are used up"),
                      (http_error(422,"invalid_request"),"request failed")):
        mode["fail"]=fail;s,d=post(a,"/second-opinion",ask,MINE);assert s==400 and word in d["error"] and MINE not in d["error"],(word,s,d)
    mode["fail"]=None
    for reply in (b"<html>",b"[]",{"answers":{}}):
        mode["reply"]=reply;s,d=post(a,"/second-opinion",ask,MINE);assert s in (400,500) and "answers" not in d,(reply,s,d)
    assert snapshot()==before
    print("PASS timeout, API errors and unreadable replies leave everything unchanged",file=sys.__stdout__)
    srv.shutdown()

dump=json.dumps(snapshot(),default=str)
assert MINE not in log.getvalue() and OWNER not in log.getvalue() and MINE not in dump and OWNER not in dump
print("PASS no key in logs or database")

# private mode uses the server key and keeps the daily cap
app.DEMO=False;app.KEY="private-key";app.DAILY=1;calls.clear();mode["reply"]=good(1)
def one(): return prism.opinion(P[:1],["covered"],False,"x",app.sarvam)
with contextlib.redirect_stdout(io.StringIO()):
    assert one()["disagreements"]==0 and calls[0][1]=="private-key"
    try: one();raise AssertionError("cap ignored")
    except ValueError as e: assert "limit" in str(e) and len(calls)==1
print("PASS private mode key and daily limit")
print("All Prism tests passed")

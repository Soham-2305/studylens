# Recall grading: safe diagnostic labels and validation inside the two-call retry. Fake Sarvam only.
import os,io,sys,json,tempfile,contextlib,datetime
os.environ.update(STUDYLENS_NO_DOTENV="1",DB=tempfile.mktemp(),SARVAM_API_KEY="secret-key-zzz");os.environ.pop("PUBLIC_DEMO_MODE",None);sys.dont_write_bytecode=True
import app

ANSWER="the scheduler picks the next process ANSWERSECRET"
MARK="REPLYSECRET"  # planted in every model reply; it must never be logged
MESSAGE="The grading reply was invalid. Nothing was saved. Try once more."
OTHER="The model reply was empty, cut off or malformed, and no retry is left. Nothing was saved. Try again later."
P=[{"concept":c,"text":c+" text","quote":"q","importance":i,"page":1,"keyword":c} for c,i in (("Scheduler",3),("Round robin",1))]
def good():
    return {"points":[{"id":0,"status":"covered","evidence":"scheduler picks","feedback":MARK},{"id":1,"status":"missing","evidence":"","feedback":MARK}],
            "errors":[],"depth":{"level":"full","note":""},"next":MARK}
def change(f): r=good();f(r);return r
err=lambda **k:{"student_says":"picks the next","correction":MARK,"type":"concept","severity":"minor",**k}
CASES=[("invalid_points",lambda r:r.pop("points")),("invalid_points",lambda r:r.update(points={})),
 ("invalid_point_count",lambda r:r["points"].pop()),("invalid_point_count",lambda r:r["points"].append(dict(r["points"][0]))),
 ("invalid_point_ids",lambda r:[p.update(id=p["id"]+1) for p in r["points"]]),("invalid_point_ids",lambda r:r["points"][0].update(id="0")),
 ("invalid_point_ids",lambda r:r["points"][1].update(id=0)),("invalid_point_ids",lambda r:r["points"].__setitem__(0,MARK)),
 ("invalid_status",lambda r:r["points"][0].update(status=MARK)),
 ("evidence_not_copied",lambda r:r["points"][0].update(evidence=MARK+" words")),("evidence_not_copied",lambda r:r["points"][0].update(evidence="scheduler")),
 ("evidence_not_copied",lambda r:r["points"][0].update(evidence="")),
 ("invalid_errors",lambda r:r.pop("errors")),("invalid_errors",lambda r:r.update(errors=[MARK])),("invalid_errors",lambda r:r.update(errors=[err(type=MARK)])),
 ("invalid_errors",lambda r:r.update(errors=[err(severity=MARK)])),("invalid_errors",lambda r:r.update(errors=[err(correction="")])),
 ("error_quote_not_copied",lambda r:r.update(errors=[err(student_says=MARK+" words")])),
 ("invalid_depth",lambda r:r.pop("depth")),("invalid_depth",lambda r:r["depth"].update(level="very thin")),
 ("missing_depth_note",lambda r:r["depth"].update(level="thin"))]

for label,f in CASES:
    try: app.grade(P,ANSWER,change(f),5);raise AssertionError("accepted: "+label)
    except app.BadGrade as e: assert e.label==label and str(e)==MESSAGE,(label,e.label)
try: app.grade([],ANSWER,good(),5);raise AssertionError
except app.BadGrade as e: assert e.label=="no_reference_points"
print("PASS every rule still rejects, with its own label")

replies=[];calls=[];log=io.StringIO()
class Res(io.BytesIO): status=200
def fake(r,timeout=None):
    body=json.loads(r.data);calls.append((r.full_url.split(".ai")[1],body))
    if r.full_url.endswith("/translate"): return Res(json.dumps({"translated_text":ANSWER}).encode())
    reply=replies.pop(0)
    finish,text=("length",'{"points":['+MARK) if reply=="cut" else ("stop",MARK+" not json") if reply=="junk" else ("stop",json.dumps(reply))
    return Res(json.dumps({"model":"sarvam-105b","usage":{},"choices":[{"finish_reason":finish,"message":{"content":text}}]}).encode())
app.urllib.request.urlopen=fake
c=app.db();c.execute("insert into topics(id,user,title,page,body) values(1,'u','T',1,'[page 1]\nx')");c.commit()
key=None
def card():  # save a checked card directly, under the key /check reads
    global key
    key="4|5|"+app.STYLES[0]  # default memory style
    c.execute("update topics set card=? where id=1",(json.dumps({key:{"points":P,"unsupported":[]}}),));c.commit()
card()
TABLES=("attempts","evidence","tasks")
def saved(): return {t:c.execute(f"select * from {t} order by rowid").fetchall() for t in TABLES}
def check(*r,lang="en-IN",answer=ANSWER):
    replies[:]=r;calls.clear()
    with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        return app.api("/check",{"user":"u","id":1,"marks":5,"lang":lang,"answer":answer})
def refused(*r,message=MESSAGE,**k):
    before=saved()
    try: check(*r,**k)
    except ValueError as e: assert str(e)==message,str(e)
    else: raise AssertionError("not refused")
    assert saved()==before and not replies
def chats(): return [b for p,b in calls if p=="/v2/chat/completions"]
def count(): return len(saved()["attempts"])

# 1. a valid first reply: one call, the same result as grading the reply directly
out=check(good());g=app.grade(P,ANSWER,good(),5)
assert len(calls)==1 and chats()[0]["max_tokens"]==8000 and count()==1 and all(out[k]==v for k,v in g.items())
assert out["score"]==75 and out["due"]==str(datetime.date.today()+datetime.timedelta(days=3))
print("PASS valid first reply: one call, unchanged result")

# 2. invalid then valid: same prompt, two calls, exactly one attempt
for first in (change(CASES[10][1]),"cut","junk"):
    n=count();out=check(first,good());a,b=chats()
    assert len(calls)==2 and count()==n+1 and out["score"]==75 and a["messages"]==b["messages"] and [a["max_tokens"],b["max_tokens"]]==[8000,16000]
print("PASS invalid first reply, valid retry: two calls, one attempt")

# 3. and 4.
refused("cut",change(CASES[9][1]));assert len(calls)==2
refused(change(CASES[9][1]),"cut");assert len(calls)==2
refused("junk",change(CASES[2][1]));assert len(calls)==2
print("PASS truncated plus invalid, in either order: two calls, nothing saved")
for label,f in CASES:
    start=log.tell();history=app.api("/list",{"user":"u"})["topics"][0]
    refused(change(f),change(f));assert len(calls)==2
    lines=[l for l in log.getvalue()[start:].splitlines() if l.startswith("Invalid grading reply")]
    assert lines==[f"Invalid grading reply: {label} limit 8000",f"Invalid grading reply: {label} limit 16000"],lines
    assert app.api("/list",{"user":"u"})["topics"][0]==history
print("PASS two invalid replies: same message, history and revision unchanged, label logged")
refused("cut","junk",message=OTHER)  # no validation failure: the old message, as before

# 6.
text=log.getvalue()
for secret in (MARK,"ANSWERSECRET","secret-key-zzz","scheduler picks","picks the next","Scheduler"): assert secret not in text,secret
print("PASS logs hold no answer, reply or key")

# 7. callers that give no check keep the old behaviour
with contextlib.redirect_stdout(log):
    replies[:]=[{"anything":1}];calls.clear();assert app.ask("s","u")=={"anything":1} and len(calls)==1
    replies[:]=["cut",{"a":2}];calls.clear();assert app.ask("s","u")=={"a":2} and len(calls)==2
    replies[:]=["junk","junk"]
    try: app.ask("s","u");raise AssertionError
    except ValueError as e: assert str(e)==OTHER
    used=[8000];replies[:]=[{"a":3}];calls.clear();app.ask("s","u",used);assert used==[8000,8000] and len(calls)==1  # as before this change
    used=[8000,16000];calls.clear()
    try: app.ask("s","u",used);raise AssertionError
    except ValueError as e: assert str(e)==OTHER and not calls
print("PASS other ask() callers unchanged")

# 8. translation happens once even when grading retries
for lang,answer in (("hi-IN","उत्तर एक"),("mr-IN","उत्तर दोन")):
    check(change(CASES[9][1]),good(),lang=lang,answer=answer)
    assert [p for p,_ in calls]==["/translate","/v2/chat/completions","/v2/chat/completions"],calls
    check(good(),lang=lang,answer=answer);assert [p for p,_ in calls]==["/v2/chat/completions"]  # cached
print("PASS Hindi and Marathi translated once")
print("All grading tests passed")

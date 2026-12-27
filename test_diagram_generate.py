# Offline regression tests for diagram generation. Only the Sarvam network call is faked: the real app.ask runs, so call counts are real.
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"  # tests must never pick up a real key from .env
import sys,json,time,tempfile,threading
os.environ["DB"]=tempfile.mktemp();os.environ.pop("SARVAM_API_KEY",None);sys.dont_write_bytecode=True
import app,diagram
queue=[];calls=[];delay=[0]
def fake(path,data):
    assert path=="/v2/chat/completions",path
    calls.append(data);time.sleep(delay[0])
    assert queue,"more model calls than the test allows"
    r=queue.pop(0)
    if isinstance(r,Exception): raise r
    content,finish=r if isinstance(r,tuple) else (r,"stop")
    return {"choices":[{"finish_reason":finish,"message":{"content":content if isinstance(content,(str,type(None))) else json.dumps(content)}}]}
app.sarvam=fake
BODY="[page 1]\n"+" ".join(f"Module {i} sends data to module {i+1} over the bus." for i in range(60))+"\nThe scheduler selects a process. The process runs on the processor. A compiler has a lexer and a parser. TCP is reliable but UDP is fast."
c=app.db()
def topic(i,title,body): c.execute("insert into topics(id,user,title,page,body) values(?,'a',?,1,?)",(i,title,body));c.commit()
topic(1,"Buses",BODY);topic(2,"Stub","[page 1]\nSee next chapter.");topic(3,"Colours","[page 1]\nRed is a warm colour that people notice. Blue is a cool colour that people find calm.")
j=lambda p,**k:app.api(p,{"user":"a",**k})
items=lambda:j("/diagram/list")["items"]
Q1,Q2="The scheduler selects a process","The process runs on the processor"
def E(a,b,q=Q1,l="uses"): return {"from":a,"to":b,"label":l,"quote":q}
GOOD={"edges":[E("Scheduler","Process"),E("Process","Processor",Q2,"runs on")],"components":[{"name":"Scheduler","explain":"picks work"}]}
def gen(*replies,kind="auto",topic=1,n=1):
    """Generate, check the exact number of model calls, return (result, newest diagram)."""
    queue[:]=replies;calls.clear();r=j("/diagram/generate",topic=topic,kind=kind)
    assert len(calls)==n,(len(calls),n);return r,items()[0]
def fails(*replies,text="",kind="auto",topic=1,n=1):
    queue[:]=replies;calls.clear();before=items()
    try: j("/diagram/generate",topic=topic,kind=kind)
    except ValueError as e: m=str(e)
    else: raise AssertionError("should have failed")
    assert len(calls)==n,(len(calls),n,m);assert text in m,m;assert items()==before,"a failed generation changed saved diagrams";return m
edges=lambda x:diagram.parse(x["text"])[0]
# 1-5 valid outputs, each kept as its own kind
for kind,said in (("flowchart","Flowchart"),("mind map","mindmap"),("block","block diagram"),("comparison","comparison_diagram"),("concept map","concept-map")):
    r,x=gen({**GOOD,"kind":said});assert x["kind"]==kind and len(edges(x))==2 and not r["dropped"],(kind,x)
    assert gen(GOOD,kind=kind)[1]["kind"]==kind and f"{kind} diagram" in calls[0]["messages"][0]["content"]
_,x=gen({"kind":"comparison","edges":[E("TCP","reliable","TCP is reliable but UDP is fast","reliability"),E("UDP","fast","TCP is reliable but UDP is fast","speed")]});assert len(edges(x))==2
# 6 nodes but zero connections: one repair, evidence checked
NODES={"edges":[],"components":[{"name":"Scheduler"},{"name":"Process"},{"name":"Processor"}]}
r,x=gen(NODES,{"edges":[E("Scheduler","Process"),E("Process","Processor",Q2)]},n=2);assert len(edges(x))==2
assert "only the listed nodes" in calls[1]["messages"][0]["content"]
# the repair may not add nodes, invent quotes, or quote a sentence that does not name both ends
fails(NODES,{"edges":[E("Scheduler","Kernel"),E("Scheduler","Processor","the scheduler drives the processor"),E("Scheduler","Processor",Q2)]},text="matching quote",n=2)
fails(NODES,{"edges":[]},text="do not state connections",n=2)
# quotes paraphrased on the first try are repaired once, and a repaired link is not also reported as left out
r,_=gen({"edges":[E("Scheduler","Process","it chooses processes somehow")]},{"edges":[E("Scheduler","Process")]},n=2);assert not r["dropped"]
assert diagram.names_in("Process","many processes") and not diagram.names_in("Process","the processor")
_,x=gen({"components":[{"name":"Scheduler"},{"name":"Process"}],"edges":[E("<Scheduler>","(Process)")]});assert edges(x)==[("<Scheduler>","(Process)","uses")]
# 7 more than 40 connections: trimmed, not rejected, and the user is told
many=[E(f"Module {i}",f"Module {i+1}",f"Module {i} sends data to module {i+1}") for i in range(55)]
r,x=gen({"edges":many});assert len(edges(x))==40 and r["trimmed"]==15
dense=[(f"N{i}",f"N{k}","") for i in range(10) for k in range(i+1,10)]  # 45 links among ten nodes
kept,left=diagram.limit(dense+[("Lexer","Parser","")])
assert left==6 and len(kept)==40 and ("Lexer","Parser","") in kept  # the only link to another part survives the cut
assert {n for e in kept for n in e[:2]}=={f"N{i}" for i in range(10)}|{"Lexer","Parser"}
# 8 duplicates, 9 self-references, 10 dangling, 11 invalid identifiers, 12 missing fields
r,x=gen({"edges":[E("Scheduler","Process",l=""),E("scheduler ","PROCESS",l="selects")]*30});assert edges(x)==[("Scheduler","Process","selects")] and not r["trimmed"]
r,x=gen({"edges":[E("Process","process"),E("Scheduler","Process")]});assert len(edges(x))==1 and r["skipped"]==1
ids={"nodes":[{"id":"n1","label":"Scheduler"},{"id":2,"label":"Process"}],"edges":[E("n1",2),E("n1","n9"),E(2,"Disk")]}
r,x=gen(ids);assert edges(x)==[("Scheduler","Process","uses")] and r["skipped"]==2
r,x=gen({"edges":[E("+","->"),E("n7","Process"),E(["a"],"Process"),E(True,"Process"),E("Scheduler","Process")]});assert len(edges(x))==1 and r["skipped"]==4
r,x=gen({"edges":[{"from":"Scheduler"},{"to":"Process","quote":Q1},"A -> B",None,{"source":"Scheduler","target":"Process","quote":Q1}]});assert len(edges(x))==1 and r["skipped"]==4
r,x=gen({"edges":[E("Ratio 1:2","A -> B",l="x:y")]});assert edges(x)==[("Ratio 1 2","A B","x y")]
# 13 empty, 14 malformed: the existing single retry, then stop
for bad in ("",None,"{broken","I cannot help with that."):
    fails(bad,bad,text="empty, cut off or malformed",n=2)
gen("",GOOD,n=2)
# 15 code fences and think blocks
gen("<think>{x}</think>```json\n"+json.dumps(GOOD)+"\n```")
# 16 truncated: retried once with more room
gen(('{"edges":[{"from":"Sch',"length"),GOOD,n=2);assert [d["max_tokens"] for d in calls]==[8000,16000]
fails(("{","length"),("{","length"),text="cut off",n=2)
# a retry and a repair never add up to more than two calls
fails("",NODES,text="do not state connections",n=2)
# 17 missing fields, 18 unexpected formats
for r in ({"components":None,"edges":GOOD["edges"]},{"components":5,"edges":GOOD["edges"]},{"components":[{"name":"Process","explain":"  "},{"explain":"x"},7],"edges":GOOD["edges"]}): gen(r)
gen({"diagram":{"connections":GOOD["edges"]},"kind":["x"]});assert items()[0]["kind"]=="concept map"
for r in ({"edges":"none"},{"refusal":"no"},{"mindmap":{"root":"x"}},{"edges":["A -> B"]},[E("Scheduler","Process")]): fails(r,text="did not return a usable diagram")
# a provider error is passed on once, never retried
fails(ValueError("Sarvam rate or quota limit reached. (HTTP 429, x)"),text="rate or quota")
# 19 insufficient evidence
fails(topic=2,text="“Stub” has too little text",n=0)
fails({"edges":[],"components":[{"name":"Red"},{"name":"Blue"}]},topic=3,text="“Colours” do not state connections")  # no sentence names both, so no repair call
fails({"edges":[]},topic=1,kind="ER",text="Try auto")
# 20 meaningful relationships succeed in one call; 21 the previously failing shapes now work
gen(GOOD)
for r in ({"edges":many[:41]},{"edges":many[:2]*25},{"edges":[E("+","-")]+GOOD["edges"]}): gen(r)
# hand-written diagrams are still validated, with messages that say what to do
for text,want in (("","at least one connection"),("\n".join(f"a{i} -> b{i}" for i in range(41)),"has 41 connections")):
    try: j("/diagram/save",topic=1,kind="block",text=text);raise AssertionError
    except ValueError as e: assert want in str(e),e
j("/diagram/save",topic=1,kind="mind map",text="Root -> Leaf")
# 24 failure keeps an existing diagram, 25 history stays readable and scorable
old=items();fails("","",n=2);assert items()==old and len(old)>10
for x in old: diagram.parse(x["text"])
assert j("/diagram/check",id=old[0]["id"],answer="Root -> Leaf")["score"]==100
print("All diagram generation tests passed")
# 22 loading state, 23 duplicate clicks, and 24/25 in the browser
try:
    from playwright.sync_api import sync_playwright
    w=sync_playwright().start();br=w.chromium.launch()
except Exception: print("Browser test skipped");sys.exit()
srv=app.ThreadingHTTPServer(("127.0.0.1",0),app.H);app.H.log_message=lambda *a:None
threading.Thread(target=srv.serve_forever,daemon=True).start()
for width in (1280,390):
    g=br.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)));g.on("console",lambda m:m.type=="error" and "400" not in m.text and "fonts" not in m.text and "ERR_" not in m.text and errs.append(m.text))
    g.route("**/fonts.googleapis.com/**",lambda r:r.abort())
    g.goto(f"http://127.0.0.1:{srv.server_address[1]}");g.fill("#user","a");g.press("#user","Tab");g.wait_for_timeout(500);g.click("[data-v=diagrams]");g.wait_for_selector("#generate")
    count=g.locator("#main details").count();b=g.locator("#generate");wide=lambda:g.evaluate("document.documentElement.scrollWidth>innerWidth")
    delay[0]=1.5;calls.clear();queue[:]=[GOOD]
    b.click();g.wait_for_selector("#generate:disabled");assert b.inner_text()=="Generating…" and "“Buses”" in g.inner_text("#main [role=status]")
    b.dispatch_event("click");b.click(force=True)
    g.click("[data-v=home]");g.click("[data-v=diagrams]");g.wait_for_selector("#generate:disabled")  # still locked after leaving and coming back
    g.wait_for_selector("#generate:enabled");g.wait_for_selector("#main details[open] svg");assert len(calls)==1 and g.locator("#main details").count()==count+1
    delay[0]=0;calls.clear();queue[:]=["",""]
    b.click();g.wait_for_selector("#main [role=status] >> text=malformed");assert b.is_enabled() and g.locator("#main details").count()==count+1 and not wide()
    queue[:]=[{"edges":many,"kind":"flowchart"}];b.click();g.wait_for_selector("#msg >> text=15 more connections");assert g.locator("#main details[open] rect").count()>30 and not wide()
    assert not errs,errs
    print(width,"browser passed; errors:",errs,"sideways:",wide())
    g.close()
br.close();w.stop()

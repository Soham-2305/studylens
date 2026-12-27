# Offline PYQ tests. No Sarvam calls.
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"  # tests must never pick up a real key from .env
import os,sys,json,tempfile,threading,urllib.request as R
os.environ["DB"]=tempfile.mktemp();os.environ.pop("SARVAM_API_KEY",None);sys.dont_write_bytecode=True
import app,pyq
from reportlab.pdfgen import canvas
def pdf(lines):
    f=tempfile.mktemp();p=canvas.Canvas(f)
    for i,l in enumerate(lines): p.drawString(40,800-20*i,l)
    p.save();return open(f,"rb").read()
a=pdf(["DBMS Examination 2024","Unit 1","Q1 a) Explain 1NF, 2NF and 3NF. (10)","b) Define a primary key. [2 marks]","2. What is a transaction? 5 marks"])
b=pdf(["DBMS Examination 2025","1. Explain 1NF, 2NF and 3NF. (10)","2. Describe a transaction. (5)","3. Explain deadlock in detail"])
srv=app.ThreadingHTTPServer(("127.0.0.1",8766),app.H);threading.Thread(target=srv.serve_forever,daemon=True).start()
def req(path,data,h={}):
    try: return json.load(R.urlopen(R.Request("http://127.0.0.1:8766"+path,data,h)))
    except R.HTTPError as e: return json.load(e)
up=lambda d,n:req("/upload",d,{"X-User":"a","X-Kind":"pyq","X-Name":n,"X-Subject":"DBMS"})
j=lambda path,user="a",**k:req(path,json.dumps({"user":user,**k}).encode())
assert up(a,"a.pdf")["added"]==3 and up(b,"b.pdf")["added"]==3 and up(a,"c.pdf")["duplicate"]=="a.pdf" and "error" in up(b"nope","x.pdf")
d=j("/pyq/list");q=d["questions"]
assert [x["number"] for x in q[:3]]==["1(a)","1(b)","2"] and [x["marks"] for x in q]==[10,2,5,10,5,None]
assert [p["year"] for p in d["papers"]]==["2024","2025"] and q[0]["unit"]=="Unit 1" and q[0]["page"]==1
assert sorted(g["kind"] for g in d["groups"])==["Exact repeat","Similar wording"]
j("/pyq/edit",id=q[5]["id"],number="3",marks="8",unit="",text="Explain deadlock.");assert j("/pyq/list")["questions"][5]["marks"]==8
assert not j("/pyq/list",user="b")["questions"] and "error" in j("/pyq/delete",user="b",id=1)
app.ask=lambda s,u:{"items":[{"id":1,"concept":"x"}]};assert "error" in j("/pyq/group",subject="DBMS")
app.ask=lambda s,u:{"items":[{"id":i["id"],"concept":"C"} for i in json.loads(u)]};j("/pyq/group",subject="DBMS")
assert all(x["concept"]=="C" for x in j("/pyq/list")["questions"])
j("/pyq/delete",id=1);assert len(j("/pyq/list")["questions"])==3
P=lambda t:pyq.extract(t)[0]
assert [(x["number"],x["marks"]) for x in P("Q.1 Explain indexing in detail (5)\nQ.2 [10] Explain normalization\nQ.3 (a) Explain hashing fully [5 marks]\nQ4 (a) Define a primary key")]==[("1",5),("2",10),("3(a)",5),("4(a)",None)]
x=P("1. Explain the ACID properties 5 Marks\nQ");assert x[0]["marks"]==5
x=P("Q.1 Attempt any two of the following (10)\n(i) Define a schema clearly\n(ii) Define an instance clearly");assert [q["number"] for q in x]==["1(i)","1(ii)"]
x=P("Q.1 (a) Explain the following points:\n1. Atomicity of work\n2. Isolation of work\nSection B\nQ.2 Explain\nrecovery over two lines (5)")
assert len(x)==2 and "Isolation" in x[0]["text"] and x[0]["review"] and x[1]["text"]=="Explain recovery over two lines"
x=P("1. Explain these features:\n1. Speed of access\n2. Safety of data\n2. What is a deadlock in detail? (5)");assert [q["number"] for q in x]==["1","2"],x
import http.client,importlib.util,sqlite3
def raw(headers,body=b""):
    h=http.client.HTTPConnection("127.0.0.1",8766);h.putrequest("POST","/upload")
    for k,v in headers.items(): h.putheader(k,v)
    h.endheaders(body);r=h.getresponse();return r.status,json.load(r)["error"]
assert raw({"X-User":"a"})[0]==411
app.MAX_MB=1;assert raw({"X-User":"a","Content-Length":"1500000"},b"x"*1500000)[0]==413;app.MAX_MB=100
app.MAX_PAGES=0;assert "pages" in up(pdf(["Q1 Explain something new here"]),"big.pdf")["error"];app.MAX_PAGES=1000
assert "damaged" in up(b"%PDF broken","bad.pdf")["error"] and "duplicate" in req("/upload",b,{"X-User":"a","X-Kind":"pyq","X-Name":"z.pdf","X-Subject":"Other"})
spec=importlib.util.spec_from_file_location("restarted","app.py");f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
assert len(f.api("/pyq/list",{"user":"a"})["questions"])==3
old=tempfile.mktemp();o=sqlite3.connect(old);o.executescript("create table questions(id integer primary key,user,paper int,number,text,marks int,unit,page int,concept);insert into questions values(1,'a',1,'1','Kept',5,'',1,null)");pyq.init(o)
assert o.execute("select text,raw from questions").fetchone()==("Kept",None)
print("All PYQ tests passed")
try:
    from playwright.sync_api import sync_playwright
    w=sync_playwright().start();br=w.chromium.launch()
except Exception: print("Browser test skipped")
else:
    files=[]
    for name,data in (("one.pdf",pdf(["Q1 Explain the first browser topic (5)"])),("two.pdf",pdf(["Q1 Explain the second browser topic (5)"])),("broken.pdf",b"%PDF broken")):
        f=os.path.join(tempfile.mkdtemp(),name);open(f,"wb").write(data);files.append(f)
    for width in (1280,390):
        g=br.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)));u=f"w{width}"
        g.goto("http://127.0.0.1:8766");g.fill("#user",u);g.press("#user","Tab");g.wait_for_timeout(500);g.click("[data-v=pyq]");g.wait_for_selector("[aria-label=Subject]")
        g.fill("[aria-label=Subject]","DBMS");g.set_input_files("[aria-label='Question papers']",files);g.click("text=Upload papers");g.click("[data-v=progress]")
        for t in ("one.pdf (0.0 MB): done","two.pdf (0.0 MB): done","broken.pdf (0.0 MB): failed"): g.wait_for_selector(f"text={t}")
        assert g.inner_text("#crumb")=="Progress";g.click("#uploads >> text=Hide");g.click("[data-v=pyq]");g.wait_for_selector("text=Papers and questions");g.reload()
        g.click("summary:has-text('one.pdf · DBMS')");g.fill("[aria-label='Question text'] >> visible=true","Corrected question text");g.click("button:has-text('Save') >> visible=true");g.wait_for_timeout(800);g.reload();g.wait_for_selector("text=Papers and questions")
        assert any(x["text"]=="Corrected question text" for x in j("/pyq/list",user=u)["questions"])
        g.click("summary:has-text('one.pdf · DBMS')");b1=g.locator("button:has-text('Remove paper') >> visible=true");b1.click();b1.click();g.wait_for_timeout(800)
        assert len(j("/pyq/list",user=u)["papers"])==1
        print(width,"browser passed; errors:",errs,"sideways:",g.evaluate("document.documentElement.scrollWidth>innerWidth"));assert not errs
    br.close();w.stop()

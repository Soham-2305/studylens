# .env loading tests. Uses fake keys in a temporary copy; your own .env is never read. No Sarvam calls.
import os,sys,glob,shutil,tempfile,subprocess
here=os.path.dirname(os.path.abspath(__file__));d=tempfile.mkdtemp()
for f in glob.glob(os.path.join(here,"*.py"))+glob.glob(os.path.join(here,"*.js"))+[os.path.join(here,"index.html")]: shutil.copy(f,d)
def run(code,env=None,dotenv=None):
    path=os.path.join(d,".env")
    if os.path.exists(path): os.remove(path)
    if dotenv is not None: open(path,"w",encoding="utf-8-sig").write(dotenv)
    e={k:v for k,v in os.environ.items() if k not in ("SARVAM_API_KEY","STUDYLENS_NO_DOTENV","PUBLIC_HOST","RENDER_EXTERNAL_HOSTNAME","DB")}
    e.update(env or {},PYTHONDONTWRITEBYTECODE="1",PYTHONIOENCODING="utf-8",  # child writes UTF-8, even on a cp1252 Windows
             DB=os.path.join(d,"t.db"))
    r=subprocess.run([sys.executable,"-c",f"import sys;sys.path.insert(0,{d!r});import app\n{code}"],env=e,cwd=tempfile.gettempdir(),capture_output=True,encoding="utf-8",errors="backslashreplace",timeout=60)  # parent reads UTF-8; bad bytes stay visible
    assert r.returncode==0,r.stderr
    assert r.stdout is not None and r.stderr is not None,"subprocess output was not captured"
    return r.stdout.strip()
FILE="SARVAM_API_KEY=fake-file-key\n"
assert run("print(app.KEY)",dotenv=FILE)=="fake-file-key"          # loaded, even from another folder and with a BOM
assert run("print(app.KEY)",{"SARVAM_API_KEY":"fake-terminal-key"},FILE)=="fake-terminal-key"
assert run("print(app.KEY)",{"SARVAM_API_KEY":""},FILE)=="fake-file-key"
assert run("print(repr(app.KEY))",dotenv="SARVAM_API_KEY=your_sarvam_api_key_here\n")=="''"
assert ".env file" in run("try: app.sarvam('/x',{})\nexcept ValueError as e: print(e)")
out=run('''import threading,urllib.request as R
s=app.ThreadingHTTPServer(("127.0.0.1",8773),app.H);threading.Thread(target=s.serve_forever,daemon=True).start()
B="http://127.0.0.1:8773"
for p in ("/","/.env","/app.py","/voice.js","/audio.js","/learn.js","/diagram.js","/prep.js"): print(R.urlopen(B+p).read().decode())
print(R.urlopen(R.Request(B+"/status",b"{}")).read().decode())''',dotenv=FILE)
assert "fake-file-key" not in out and '"ai": true' in out
assert ".env\n" in open(os.path.join(here,".gitignore"),encoding="utf-8").read()
shutil.rmtree(d)
print("All .env tests passed")

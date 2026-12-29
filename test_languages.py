"""Offline multilingual tests. Sarvam is replaced by a fake; nothing is sent anywhere."""
import os;os.environ["STUDYLENS_NO_DOTENV"]="1"  # tests must never pick up a real key from .env
import sys,json,re,tempfile,base64,io,wave,urllib.request
os.environ["DB"]=tempfile.mktemp();os.environ.pop("SARVAM_API_KEY",None);os.environ.pop("PUBLIC_DEMO_MODE",None);sys.dont_write_bytecode=True
def no_network(*a,**k): raise AssertionError("a test tried to use the network")
urllib.request.urlopen=no_network
import app,languages
TEN=["hi-IN","mr-IN","bn-IN","gu-IN","ta-IN","te-IN","kn-IN","ml-IN","pa-IN","od-IN"]
WORD={"hi-IN":"अ","mr-IN":"म","bn-IN":"অ","gu-IN":"અ","ta-IN":"அ","te-IN":"అ","kn-IN":"ಅ","ml-IN":"അ","pa-IN":"ਅ","od-IN":"ଅ","hi-Latn":"matlab"}
assert set(languages.NAMES)==set(TEN)|{"en-IN","hi-Latn"} and set(app.LANGS)==set(languages.NAMES)
b=io.BytesIO()
with wave.open(b,"wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(bytes(1600))
calls=[];mode={"fail":False,"drop":False,"english":False}
def fake(path,d,timeout=120):
    calls.append((path,d))
    if path=="/translate":
        if mode["fail"]: raise ValueError("Sarvam credits are used up. (HTTP 402, x)")
        text=d["input"]
        if mode["drop"]: text=re.sub(r"\[\[\d+\]\]","",text)
        if d["target_language_code"]=="en-IN": return {"translated_text":"the learning rate scales each step"}
        if mode["english"]: return {"translated_text":text}
        target="hi-Latn" if d["model"]=="mayura:v1" else d["target_language_code"]
        return {"translated_text":WORD[target]+" "+text}
    if path=="/speech-to-text": return {"transcript":"spoken words"}
    if path=="/text-to-speech": return {"audios":[base64.b64encode(b.getvalue()).decode()]}
    raise AssertionError(path)
app.sarvam=fake
def fake_ask(system,user,used=None,check=None):
    calls.append(("ask",system))
    if "viva" in system: return {"status":"covered","evidence":"scales each step","feedback":"Good","followup":"Why does the size matter?"}
    if "Grade" in system:
        r={"points":[{"id":0,"status":"covered","evidence":"scales each step","feedback":"You explained the scaling clearly here"}],"errors":[],"depth":{"level":"full","note":""},"next":"Revise the update rule once more today"}
        check(r);return r
    return {"answer":"It scales each step.","quote":""}
app.ask=fake_ask
P={"concept":"Learning rate","text":"The learning rate scales each step.","quote":"scaled by the learning rate","keyword":"rate","importance":3,"page":4}
card={"explanation":"The CPU uses E = mc^2 and calls update_weights(x) in O(n log n) time.","detailed":"","mnemonic":"Remember the rate first","difficulty":"easy",
      "definitions":["Step size is how far each update moves"],"questions":["Why does the learning rate matter so much?"],"prerequisite":None,"unsupported":[],"points":[P]}
c=app.db()
c.execute("insert into topics(id,user,title,page,body,card) values(1,'a','Gradient descent',4,'[page 4]\nscaled by the learning rate',?)",(json.dumps({"4|5|acronym":card}),));c.commit()
api=lambda p,u="a",**k:app.api(p,{"user":u,**k})
translations=lambda:[d for p,d in calls if p=="/translate"]

# English is untouched and costs nothing
r=api("/card",id=1,marks=5);assert "translations" not in r and not calls
# all ten languages and Hinglish: study card, grading feedback, viva, question, audio, speech input
for lang in TEN+["hi-Latn"]:
    calls.clear()
    r=api("/card",id=1,marks=5,output=lang);t=r["translations"]
    assert r["explanation"]==card["explanation"] and r["points"][0]=={**P},"English originals must not change"
    assert r["points"][0]["quote"]==P["quote"] and r["points"][0]["page"]==4 and not r["translation_note"],(lang,r["translation_note"])
    for key in (card["explanation"],P["text"],P["concept"],card["definitions"][0],card["questions"][0],card["mnemonic"],"Gradient descent"): assert t[key].startswith(WORD[lang]),(lang,key,t.get(key))
    for span in ("CPU","E = mc^2","update_weights(x)","O(n log n)"): assert span in t[card["explanation"]],(lang,span,t[card["explanation"]])
    sent=translations()
    assert all("E = mc^2" not in d["input"] and "update_weights" not in d["input"] for d in sent),"protected spans must not be sent for translation"
    if lang=="hi-Latn": assert all((d["model"],d["mode"],d["output_script"],d["target_language_code"])==("mayura:v1","code-mixed","roman","hi-IN") and len(d["input"])<=1000 for d in sent)
    else: assert all(d["model"]=="sarvam-translate:v1" and d["target_language_code"]==lang and "mode" not in d for d in sent)
    calls.clear();again=api("/card",id=1,marks=5,output=lang,cached=True);assert again["translations"]==t and not calls,"second view must be free"
    g=api("/check",id=1,marks=5,lang=lang,output=lang,answer="the learning rate scales each step")
    assert g["score"]==100 and g["model"][0]["text"]==P["text"] and g["covered"][0]["feedback"]=="You explained the scaling clearly here"
    assert g["translations"]["You explained the scaling clearly here"].startswith(WORD[lang]) and g["translations"][g["next"]].startswith(WORD[lang])
    v=api("/learn/viva/start",topic=1,mode="basic",length=1,output=lang);assert v["translations"][v["question"]].startswith(WORD[lang])
    v=api("/learn/viva/answer",id=v["id"],answer="it scales each step",lang=lang,output=lang)
    assert v["translations"]["Good"].startswith(WORD[lang]) and v["translations"][v["question"]].startswith(WORD[lang])
    q=api("/ask",id=1,question="What does the rate do?",lang=lang);assert q["answer"].startswith(WORD[lang]) and q["english"]=="It scales each step."
    calls.clear();api("/speak",text="It scales each step of the update.",lang=lang)
    assert [d["target_language_code"] for p,d in calls if p=="/text-to-speech"]==[languages.base(lang)]
    calls.clear();assert app.transcribe("a",lang,"audio/webm",lang.encode())["transcript"]=="spoken words"
    assert calls[0][1]["language_code"]==languages.base(lang)
    print("PASS",languages.NAMES[lang])

# Marathi requests are what they were before
assert languages.request("x","en-IN","mr-IN")=={"input":"x","source_language_code":"en-IN","target_language_code":"mr-IN","model":"sarvam-translate:v1"}
# a lost placeholder falls back to translating around the formula, which stays intact
mode["drop"]=True
out=app.translate(c,"b","The value of the force is F = m*a in this case.","en-IN","ta-IN")
assert "F = m*a" in out and out.count(WORD["ta-IN"])==2,out
mode["drop"]=False
# formulas alone are never sent, and ordinary prose is not treated as code
calls.clear();assert app.translate(c,"b","E = mc^2","en-IN","ta-IN")=="E = mc^2" and not calls
assert not languages.PROTECT.search("Round robin gives every process a time slice, in turn (see page 3).")
print("PASS formulas and code")
# failure: the card still arrives in English with a reason, one failing call only, and the score is still saved
mode["fail"]=True;calls.clear()
r=api("/card",id=1,marks=5,output="bn-IN",cached=True);assert not calls and r["translations"],"saved translations survive an outage"
c.execute("delete from cache");c.commit();calls.clear()
r=api("/card",id=1,marks=5,output="bn-IN");assert r["translations"]=={} and "credits are used up" in r["translation_note"] and len(translations())==1
before=c.execute("select count(*) from attempts").fetchone()[0]
g=api("/check",id=1,marks=5,lang="en-IN",output="bn-IN",answer="the learning rate scales each step")
assert g["score"]==100 and g["translation_note"] and c.execute("select count(*) from attempts").fetchone()[0]==before+1
mode["fail"]=False;mode["english"]=True
r=api("/card",id=1,marks=5,output="kn-IN");assert card["explanation"] not in r["translations"] and "did not return Kannada" in r["translation_note"]
mode["english"]=False
r=api("/card",id=1,marks=5,output="kn-IN");assert not r["translation_note"],"a failed translation must not be cached"
for call in (lambda:api("/card",id=1,marks=5,output="fr-FR"),lambda:api("/speak",text="hi",lang="ur-IN"),lambda:api("/check",id=1,marks=5,lang="xx",answer="a b"),
             lambda:api("/learn/viva/start",topic=1,mode="basic",output="as-IN")):
    calls.clear()
    try: call();raise AssertionError("unsupported language accepted")
    except ValueError as e: assert "Unsupported language" in str(e) and not calls
print("PASS failures and unsupported languages")
# selection, persistence and switching in a real browser
try:
    from playwright.sync_api import sync_playwright
    import threading
    w=sync_playwright().start();br=w.chromium.launch()
except Exception: print("Browser test skipped")
else:
    srv=app.ThreadingHTTPServer(("127.0.0.1",8781),app.H);srv.RequestHandlerClass.log_message=lambda *a:None;threading.Thread(target=srv.serve_forever,daemon=True).start()
    for width in (1280,390):
        g=br.new_page(viewport={"width":width,"height":850});errs=[];g.on("pageerror",lambda e:errs.append(str(e)))
        g.route(re.compile(r"https://fonts\."),lambda route:route.abort())
        g.goto("http://127.0.0.1:8781");g.fill("#user","a");g.press("#user","Tab")
        assert g.eval_on_selector("#lang","s=>s.options.length")==12
        for lang in TEN+["hi-Latn","en-IN"]:
            g.goto("http://127.0.0.1:8781/#home");g.select_option("#lang",lang);g.reload();assert g.input_value("#lang")==lang,"language must persist"
        g.select_option("#lang","mr-IN");g.click("#topics >> button:text-is('Study')")
        g.wait_for_selector("article h2");article=lambda:g.inner_text("article")
        assert WORD["mr-IN"]+" The learning rate scales each step." in article() and "Page 4: “scaled by the learning rate”" in article() and "E = mc^2" in article()
        g.select_option("select[aria-label='Study language']","ta-IN");g.wait_for_selector(f"article >> text={WORD['ta-IN']} The learning rate scales each step.")
        g.click("text=Hide notes and recall");assert g.input_value("select[aria-label='Answer language']")=="ta-IN"
        g.fill("textarea","the learning rate scales each step");g.click("button:text-is('Check my answer')");g.wait_for_selector(".score")
        assert WORD["ta-IN"]+" You explained the scaling clearly here" in g.inner_text(".feedback")
        g.click("[data-v=viva]");g.wait_for_selector("select[aria-label=Topic]");g.click("button:text-is('Start viva')");g.wait_for_selector("select[aria-label='Viva language']")
        g.wait_for_selector(f"text={WORD['ta-IN']} Explain Learning rate?")
        g.select_option("select[aria-label='Viva language']","bn-IN");g.wait_for_selector(f"text={WORD['bn-IN']} Explain Learning rate?")
        g.goto("http://127.0.0.1:8781/#home");g.select_option("#lang","en-IN");g.click("#topics >> button:text-is('Study')");g.wait_for_selector("article h2")
        assert WORD["mr-IN"]+" The" not in article() and "The learning rate scales each step." in article()
        print(width,"browser language flow passed; errors:",errs,"sideways:",g.evaluate("document.documentElement.scrollWidth>innerWidth"));assert not errs
    br.close();w.stop()
print("All language tests passed")

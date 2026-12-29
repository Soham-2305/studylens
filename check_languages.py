# Paid live check: one small translation per study language (11 requests, about 600 characters). Never prints the key.
import app,languages
TEXT="Round robin gives every process a time slice of q ms."
failed=[]
for code,name in languages.NAMES.items():
    if code=="en-IN": continue
    try:
        out=app.sarvam("/translate",languages.request(TEXT,"en-IN",code))["translated_text"]
        if languages.looks_wrong(TEXT,out,code): raise ValueError("reply is not in this language's script")
        print(f"OK   {name}: {out}")
    except (ValueError,KeyError,TypeError) as e:
        failed.append(name);print(f"FAIL {name}: {e}")
raise SystemExit("Failed: "+", ".join(failed) if failed else 0)

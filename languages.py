"""Output languages, and protection for formulas and code while they pass through translation. No network here."""
import re
# "hi-Latn" is StudyLens's own code for the English-Hinglish mix; Sarvam is asked for code-mixed hi-IN in Latin script.
NAMES={"en-IN":"English","hi-Latn":"English-Hinglish","hi-IN":"Hindi","mr-IN":"Marathi","bn-IN":"Bengali","gu-IN":"Gujarati",
       "ta-IN":"Tamil","te-IN":"Telugu","kn-IN":"Kannada","ml-IN":"Malayalam","pa-IN":"Punjabi","od-IN":"Odia"}
SCRIPT={"hi-IN":"\u0900-\u097f","mr-IN":"\u0900-\u097f","bn-IN":"\u0980-\u09ff","pa-IN":"\u0a00-\u0a7f","gu-IN":"\u0a80-\u0aff",
        "od-IN":"\u0b00-\u0b7f","ta-IN":"\u0b80-\u0bff","te-IN":"\u0c00-\u0c7f","kn-IN":"\u0c80-\u0cff","ml-IN":"\u0d00-\u0d7f"}
def base(lang): return "hi-IN" if lang=="hi-Latn" else lang  # the code Sarvam speech and text-to-speech understand
def check(lang):
    if lang not in NAMES: raise ValueError("Unsupported language.")
    return lang
def request(text,source,target):
    body={"input":text,"source_language_code":base(source),"target_language_code":base(target),"model":"sarvam-translate:v1"}
    if target=="hi-Latn": body.update(model="mayura:v1",mode="code-mixed",output_script="roman")
    return body
def limits(target): return (900,1000) if target=="hi-Latn" else (1900,2000)  # our chunk size, Sarvam's maximum

_TERM=r"(?:[\w^√∑∫]|\.(?=\w)|\([^()\n]*\)|\[[^\[\]\n]*\])+"
PROTECT=re.compile("|".join((
    r"```[\s\S]*?```",r"`[^`\n]+`",r"\$\$[\s\S]+?\$\$",r"\$[^$\n]+\$",r"\[\[\d+\]\]",
    r"https?://[^\s)]*[^\s).,;]",
    r"(?m:^.*(?:[{}]|[=(].*;)[ \t]*$)",                                   # a line of code
    r"\b[OΘΩ]\((?:[^()\n]|\([^()\n]*\))*\)",                             # complexity: O(n log n)
    rf"{_TERM}(?:\s*[+\-*/×÷·]\s*{_TERM})*\s*(?:==|!=|<=|>=|=|≤|≥|≠|≈)\s*{_TERM}(?:\s*(?:==|<=|>=|=|≤|≥|[+\-*/×÷·^])\s*{_TERM})*",
    r"\b[A-Za-z_]\w*\((?:|\w|[^()\n]*[,=_][^()\n]*)\)",                  # f(), f(x), f(a, b)
    r"\b[A-Za-z]+(?:_\w+)+\b",r"\b[a-z]+(?:[A-Z][a-z0-9]*)+\b",          # snake_case, camelCase
    r"\bC(?:\+\+|#)",r"\b[A-Z][A-Z0-9]{1,5}s?(?:/[A-Z0-9]+)*\b")))         # C++, CPU, TCP/IP

def translate(text,target,call):
    """Translate text with call(part)->str, leaving protected spans exactly as written."""
    spans=[m.group() for m in PROTECT.finditer(text) if m.group()]
    if not spans: return call(text)
    words=lambda s:any(c.isalpha() for c in s)
    if not words(PROTECT.sub(" ",text)): return text
    count=iter(range(len(spans)))
    masked=PROTECT.sub(lambda m:f"[[{next(count)}]]" if m.group() else "",text)
    if len(masked)<=limits(target)[1]:
        out=call(masked)
        found=re.findall(r"\[\s*\[\s*(\d+)\s*\]\s*\]",out)
        if sorted(map(int,found))==list(range(len(spans))):
            return re.sub(r"\[\s*\[\s*(\d+)\s*\]\s*\]",lambda m:spans[int(m[1])],out)
    # A placeholder was lost or changed: translate only the words between the protected spans.
    out="";end=0
    for m in [*PROTECT.finditer(text),None]:
        gap=text[end:m.start() if m else len(text)];core=gap.strip()
        if words(core): gap=gap[:len(gap)-len(gap.lstrip())]+call(core)+gap[len(gap.rstrip()):]
        out+=gap
        if m: out+=m.group();end=m.end()
    return out
def looks_wrong(source_text,result,target):
    """A sentence that comes back with none of the target script was not translated."""
    return target in SCRIPT and len(source_text.split())>=6 and not re.search(f"[{SCRIPT[target]}]",result)

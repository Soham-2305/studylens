# One tiny paid request. Never prints the key.
import app
try:
    out=app.sarvam("/v2/chat/completions",{"model":"sarvam-105b","max_tokens":500,"reasoning_effort":"low",
        "messages":[{"role":"user","content":"Reply with the single word: ready"}]})
    print("Reply:",out["choices"][0]["message"]["content"])
except (ValueError,KeyError,IndexError,TypeError) as e:
    raise SystemExit(f"Test failed: {e}")

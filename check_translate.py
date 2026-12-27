# One small PAID request (under 100 characters). Never prints the key.
import app
try:
    out=app.sarvam("/translate",{"input":"ग्रेडिएंट डिसेंट हर कदम पर त्रुटि को कम करता है।","source_language_code":"hi-IN","target_language_code":"en-IN","model":"sarvam-translate:v1"})
    print("Translation:",out["translated_text"])
    print("Expected meaning: gradient descent reduces the error at every step.")
except (ValueError,KeyError) as e: raise SystemExit(f"Test failed: {e}")

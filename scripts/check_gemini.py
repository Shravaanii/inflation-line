"""Check why the Ask page is (or isn't) using Gemini.

Run from the inflation-line folder, with the virtual environment turned on:
    python scripts/check_gemini.py

It never prints your key. It only says whether one was found and what Google answered.
"""
import os
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / ".streamlit" / "secrets.toml"
MODELS = ["gemini-flash-latest", "gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-2.5-flash"]


def step(n, text):
    print(f"\n[{n}] {text}")


step(1, "Looking for the secrets file ...")
if not SECRETS.exists():
    print(f"   NOT FOUND: {SECRETS}")
    others = list(ROOT.rglob("secrets.toml*"))
    if others:
        print("   Found these instead:", *[f"      {p}" for p in others], sep="\n")
    print("   Fix: the file must be named exactly secrets.toml (not secrets.toml.txt) and sit in the .streamlit folder.")
    sys.exit(1)
print(f"   OK: {SECRETS}")

step(2, "Reading the key from it ...")
try:
    data = tomllib.loads(SECRETS.read_text(encoding="utf-8-sig"))
except Exception as e:
    print(f"   The file has a typo: {e}")
    print('   It must contain exactly one line like:  GEMINI_API_KEY = "your-key"   (with the quotes)')
    sys.exit(1)
key = data.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
if not key:
    print("   No GEMINI_API_KEY inside. Keys found:", list(data) or "none")
    sys.exit(1)
key = key.strip()
print(f"   OK: a key was found. It starts with '{key[:3]}...' and is {len(key)} characters long.")
if key.startswith("your") or "paste" in key:
    print("   This still looks like the example text, not a real key.")
    sys.exit(1)

step(3, "Checking the Gemini library ...")
try:
    import google.genai as genai_mod
    from google import genai
    from google.genai import types
    print(f"   OK: google-genai version {getattr(genai_mod, '__version__', 'unknown')}")
except ImportError:
    print("   NOT INSTALLED. Fix: pip install -r requirements.txt")
    sys.exit(1)

step(4, "Asking Gemini a tiny question ...")
client = genai.Client(api_key=key)
for m in MODELS:
    try:
        r = client.models.generate_content(model=m, contents="Reply with the single word OK.",
                                           config=types.GenerateContentConfig(max_output_tokens=5))
        print(f"   SUCCESS with {m}: Gemini replied '{(r.text or '').strip()}'.")
        print("\nAll good. Restart the app (Ctrl + C, then streamlit run streamlit_app.py) and open Ask again.")
        sys.exit(0)
    except Exception as e:
        msg = str(e)
        print(f"   {m}: {msg[:200]}")
        if "404" in msg or "NOT_FOUND" in msg or "not found" in msg.lower():
            continue
        if "401" in msg or "UNAUTHENTICATED" in msg or "API_KEY_INVALID" in msg or "ACCESS_TOKEN_TYPE" in msg:
            print("   -> Google rejected the key. Make a new key in https://aistudio.google.com/apikey and paste it again.")
        elif "429" in msg or "RESOURCE_EXHAUSTED" in msg:
            print("   -> The key works, but the free limit is used up for now. Try again later.")
        elif "blocked" in msg.lower() or "proxy" in msg.lower():
            print("   -> A network or firewall (office/college Wi-Fi, VPN) is blocking Google. Try another network.")
        elif "403" in msg or "PERMISSION_DENIED" in msg:
            print("   -> The key's project can't use Gemini. Create the key from Google AI Studio, not Cloud Console.")
        else:
            print("   -> Could not reach Google. Check your internet connection or VPN.")
        sys.exit(1)
print("   None of the models were available for this key.")

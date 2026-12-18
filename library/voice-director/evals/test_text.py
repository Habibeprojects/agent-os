"""Unit tests for ear.py's text normalisation (no audio, no models): python evals/test_text.py"""
import difflib, importlib.util, os, re, sys, types
src = open(os.path.join(os.path.dirname(__file__), "..", "scripts", "ear.py"), encoding="utf-8").read()
# load only the pure text helpers (everything between the markers), without running the script
block = src[src.index("# ---------- text normalisation ----------"): src.index("# ---------- measures ----------")]
ns = {"re": re}; exec(block, ns)
tokens, compact, script_names = ns["tokens"], ns["compact"], ns["script_names"]
fails = 0
def ok(name, cond):
    global fails; print(("PASS  " if cond else "FAIL  ") + name); fails += 0 if cond else 1
ok("digits equal number words", tokens("From 249 euros in 2026") == tokens("From two hundred forty-nine euros in twenty twenty-six"))
ok("a missing word still differs", tokens("Book now at our site") != tokens("Book at our site"))
ok("inline tags ignored", tokens("Hello <breath> world") == tokens("Hello world"))
ok("url form counts as same letters", difflib.SequenceMatcher(None, compact(tokens("desertmagic.ma")), compact(tokens("desert magic dot M A"))).ratio() >= 0.97)
ok("real misread is below the form threshold", difflib.SequenceMatcher(None, compact(tokens("checks in on Telegram")), compact(tokens("checks in on Tondogram"))).ratio() < 0.97)
n = script_names("Welcome to Desert Magic Tours. Our tour of Merzouga with Hermes Agent. You tell it in ONE message.")
ok("names found (mid-sentence and leading brand)", {"Merzouga", "Hermes", "Agent", "Desert", "Magic", "Tours"} <= set(n))
ok("sentence starters and CAPS emphasis are not names", not ({"Welcome", "Our", "You", "ONE"} & set(n)))
print("all passed" if not fails else f"{fails} failed"); sys.exit(1 if fails else 0)

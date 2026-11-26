import json
import subprocess
import sys
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def cmd(*args):
    r=subprocess.run([sys.executable,"-m","tastevector.cli",*args],cwd=ROOT,text=True,capture_output=True,check=True)
    return r.stdout
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/"profile.json";q=Path(d)/"other.json"
    print("SYNTHETIC preferences; no actual users or local LLM.")
    print(cmd("train","--data","examples/feedback.json","--out",str(p)))
    print(cmd("train","--data","examples/opposite-feedback.json","--out",str(q)))
    for f,expected in [(p,"brief"),(q,"elaborate")]:
        r=json.loads(cmd("rank","--profile",str(f),"--data","examples/candidates.json","--task","unseen"));assert r["preferred_id"]==expected
        print("Different synthetic profile:\n"+json.dumps(r,indent=2))
    print("Next comparison:\n"+cmd("next","--profile",str(p),"--data","examples/candidates.json","--task","unseen"))
    print("Synthetic grouped evaluation (not product evidence):\n"+cmd("evaluate","--data","examples/feedback.json"))
    print("Synthetic demo passed.")

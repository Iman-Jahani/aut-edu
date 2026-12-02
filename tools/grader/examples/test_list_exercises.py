"""python3 tools/grader/examples/test_list_exercises.py — each ready exercise accepts its correct solution and rejects the wrong one."""
import json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from list_exercises import EXERCISES

GR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def grade(code, test):
    d = tempfile.mkdtemp()
    try:
        for f in ("main.py", "runner.py", "fnrunner.py"):
            shutil.copy(os.path.join(GR, f), d)
        open(os.path.join(d, "student.py"), "w", encoding="utf-8").write(code)
        open(os.path.join(d, "spec.json"), "w", encoding="utf-8").write(json.dumps({"tests": [test]}))
        p = subprocess.run([sys.executable, "main.py"], cwd=d, capture_output=True, text=True, timeout=120)
        assert p.returncode == 0, p.stderr
        return json.loads(p.stdout)["results"][0]
    finally:
        shutil.rmtree(d, ignore_errors=True)


fails = 0
for name, ex in EXERCISES.items():
    test = {"kind": "function", **{k: ex[k] for k in ("fn", "mode", "compare", "cases", "generator", "solution")}, "gen_count": 30}
    ok_r, bad_r = grade(ex["correct"], test), grade(ex["wrong"], test)
    good = ok_r["passed"] and not bad_r["passed"] and not ok_r["error"] and not bad_r["error"]
    fails += 0 if good else 1
    print(("PASS " if good else "FAIL ") + name, "| correct %d/%d" % (ok_r["runs_passed"], ok_r["runs"]), "| wrong %d/%d" % (bad_r["runs_passed"], bad_r["runs"]))
    if not good:
        print("   ", ok_r, bad_r)
print("failures:", fails)
sys.exit(1 if fails else 0)

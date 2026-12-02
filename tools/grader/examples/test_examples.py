"""Runs the chapter-4 example checkers against correct (differently-ordered) and wrong student programs.
   python3 tools/grader/examples/test_examples.py"""
import json, os, shutil, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import students_ch4 as S

HERE = os.path.dirname(os.path.abspath(__file__))
GR = os.path.join(HERE, "..")


def grade(code, checker_file, runs=20):
    d = tempfile.mkdtemp()
    try:
        for f in ("main.py", "runner.py", "fnrunner.py"):
            shutil.copy(os.path.join(GR, f), d)
        open(os.path.join(d, "student.py"), "w", encoding="utf-8").write(code)
        test = {"kind": "checker", "input": "", "expected": "", "runs": runs, "checker": open(os.path.join(HERE, checker_file), encoding="utf-8").read()}
        open(os.path.join(d, "spec.json"), "w", encoding="utf-8").write(json.dumps({"tests": [test], "timeout": 5, "budget": 100}))
        p = subprocess.run([sys.executable, "main.py"], cwd=d, capture_output=True, text=True, timeout=200)
        assert p.returncode == 0, p.stderr
        return json.loads(p.stdout)["results"][0]
    finally:
        shutil.rmtree(d, ignore_errors=True)


fails = 0
def expect(name, code, checker, should_pass):
    global fails
    r = grade(code, checker)
    ok = r["passed"] == should_pass and not (r["error"] or "").startswith("خطا در چک")
    fails += 0 if ok else 1
    why = "" if r["passed"] else "  [" + (r["message"] or r["error"] or "") + "]"
    print(("PASS " if ok else "FAIL ") + name + ("  (accepted)" if r["passed"] else "  (rejected)") + why)


P, D = "ch4_parking_checker.py", "ch4_darts_checker.py"
expect("parking A: leave at start, duration only for admitted", S.PARKING_A, P, True)
expect("parking B: arrivals drawn up-front, duration for every car, leave at end", S.PARKING_B, P, True)
expect("parking C: random()/randrange variant", S.PARKING_C, P, True)
expect("parking wrong: exited = admitted", S.PARKING_W_EXITED_ALL, P, False)
expect("parking wrong: revenue includes parked cars", S.PARKING_W_REVENUE_ALL, P, False)
expect("parking wrong: hard-coded sample output", S.PARKING_W_HARDCODED, P, False)
expect("parking wrong: average divided by 7", S.PARKING_W_AVG, P, False)
expect("parking wrong: arrivals only 0..2", S.PARKING_W_ARRIVALS_RANGE, P, False)
expect("darts A: random()", S.DARTS_A, D, True)
expect("darts B: randint thresholds, player 2 throws first", S.DARTS_B, D, True)
expect("darts C: random.choices", S.DARTS_C, D, True)
expect("darts wrong: bonus when total >= 50", S.DARTS_W_BONUS_GE, D, False)
expect("darts wrong: bonus not shown as 4th term", S.DARTS_W_NO_BONUS_TERM, D, False)
expect("darts wrong: winner reversed", S.DARTS_W_WINNER, D, False)
expect("darts wrong: uniform 1/3 instead of 50/25/10", S.DARTS_W_UNIFORM, D, False)
expect("darts wrong: hard-coded sample output", S.DARTS_W_HARDCODED, D, False)
print("\nfailures:", fails)
sys.exit(1 if fails else 0)

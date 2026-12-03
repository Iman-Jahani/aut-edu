"""Local tests for the server-side grader harness:  python3 tools/grader/test_grader.py"""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def grade(code, tests, **extra):
    d = tempfile.mkdtemp()
    try:
        for f in ("main.py", "runner.py", "fnrunner.py"):
            shutil.copy(os.path.join(HERE, f), d)
        open(os.path.join(d, "student.py"), "w", encoding="utf-8").write(code)
        open(os.path.join(d, "spec.json"), "w", encoding="utf-8").write(json.dumps({"tests": tests, **extra}))
        p = subprocess.run([sys.executable, "main.py"], cwd=d, capture_output=True, text=True, timeout=120)
        assert p.returncode == 0, p.stderr
        return json.loads(p.stdout)["results"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


fails = 0
def check(name, cond, extra=""):
    global fails
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  -> " + str(extra)))
    fails += 0 if cond else 1


# 1. plain exact, with input() whose prompt must NOT pollute the output
r = grade('a=int(input("عدد؟ "))\nprint(a*2)', [{"kind": "exact", "input": "4\n", "expected": "8"}])
check("exact pass", r[0]["passed"], r)
r = grade('print(1)', [{"kind": "exact", "input": "", "expected": "2"}])
check("exact fail", not r[0]["passed"] and r[0]["actual"] == "1", r)

# 2. runtime error + hidden test masks input/expected/actual
r = grade('print(1/0)', [{"kind": "exact", "input": "secret-in", "expected": "secret-out", "hidden": True}])
check("hidden masks details", r[0]["input"] == "" and r[0]["expected"] == "" and r[0]["actual"] == "" and "ZeroDivisionError" in r[0]["error"], r)

# 3. seeded exact: same seed -> same output; teacher computes expected with the same seed
import random as _r
g = _r.Random(7); exp = str(g.randint(1, 100))
r = grade('import random\nprint(random.randint(1,100))', [{"kind": "exact", "expected": exp, "random": "seed: 7"}])
check("seeded exact", r[0]["passed"], (r, exp))

# 4. scripted values: independent queues per function, any interleaving of different functions
code = 'import random\nd=random.randint(1,6)\nc=random.choice(["a","b","c"])\nprint(d, c)'
r = grade(code, [{"kind": "exact", "expected": "4 c", "random": "randint: 4\nchoice: 2"}])
check("scripted pass", r[0]["passed"], r)
code2 = 'import random\nc=random.choice(["a","b","c"])\nd=random.randint(1,6)\nprint(d, c)'
r = grade(code2, [{"kind": "exact", "expected": "4 c", "random": "randint: 4\nchoice: 2"}])
check("scripted order across different functions is irrelevant", r[0]["passed"], r)
r = grade('import random\nrandom.randint(1,6)\nrandom.randint(1,6)\nprint(1)', [{"kind": "exact", "expected": "1", "random": "randint: 4"}])
check("scripted exhausted -> clear message", (not r[0]["passed"]) and "بیشتر از 1 بار" in (r[0]["error"] or ""), r)
r = grade('import random\nprint(random.randint(1,6))', [{"kind": "exact", "expected": "9", "random": "randint: 9"}])
check("scripted out of range -> error", not r[0]["passed"] and "خارج از بازه" in (r[0]["error"] or ""), r)
r = grade('from random import randint\nprint(randint(1,6))', [{"kind": "exact", "expected": "5", "random": "randint: 5"}])
check("from random import randint is patched too", r[0]["passed"], r)

# 5. checker: dice simulation, every run must satisfy the property
chk = "def check(ctx):\n    n = ctx.numbers()\n    assert len(n)==1, 'باید فقط یک عدد چاپ کنی'\n    assert 1 <= n[0] <= 6, 'عدد باید بین ۱ تا ۶ باشه'\n"
r = grade('import random\nprint(random.randint(1,6))', [{"kind": "checker", "checker": chk, "runs": 8}])
check("checker pass over 8 runs", r[0]["passed"] and r[0]["runs_passed"] == 8, r)
r = grade('import random\nprint(random.randint(1,7))', [{"kind": "checker", "checker": chk, "runs": 20}])
check("checker fails when out of range sometimes", not r[0]["passed"] and "بین ۱ تا ۶" in r[0]["message"], r)
r = grade('print(3)', [{"kind": "checker", "checker": chk, "runs": 5, "hidden": True}, {"kind": "checker", "checker": "def check(ctx): pass\ndef check_all(cs):\n    assert len({c.stdout for c in cs})>1, 'خروجی همیشه یکسانه (hardcode؟)'", "runs": 5}])
check("check_all catches hardcoded output", r[0]["passed"] and not r[1]["passed"] and "hardcode" in r[1]["message"], r)
# trace-based: printed sum must equal the sum of generated values, order-independent
chk2 = "def check(ctx):\n    vals = ctx.results_of('randint')\n    assert len(vals)==2, 'دو بار randint'\n    assert ctx.numbers()==[sum(vals)], 'جمع اشتباه'"
r = grade('import random\na=random.randint(1,6)\nb=random.randint(1,6)\nprint(a+b)', [{"kind": "checker", "checker": chk2, "runs": 6}])
check("checker uses trace of random calls", r[0]["passed"], r)
r = grade('import random\nrandom.randint(1,6)\nrandom.randint(1,6)\nprint(7)', [{"kind": "checker", "checker": chk2, "runs": 6}])
check("hardcoded sum is rejected", not r[0]["passed"], r)
r = grade('print(1)', [{"kind": "checker", "checker": "def check(ctx):\n    undefined_name", "runs": 2}])
check("broken checker is reported as checker error", "چک‌کننده" in (r[0]["error"] or "") and "NameError" in r[0]["error"], r)

# 6. safety: infinite loop, flood of output, student cannot read the spec / checker
r = grade('while True: pass', [{"kind": "exact", "expected": "x"}], timeout=1)
check("infinite loop -> timeout", not r[0]["passed"] and "طول کشید" in r[0]["error"], r)
r = grade('while True: print("x"*1000)', [{"kind": "exact", "expected": "x"}], timeout=5)
check("output flood is cut", not r[0]["passed"] and r[0]["error"], r)
spy = 'import os, glob\nfound = [p for p in glob.glob("/tmp/**/spec.json", recursive=True)] + glob.glob("spec.json") + glob.glob("../spec.json")\nprint(len(found))'
r = grade(spy, [{"kind": "exact", "expected": "0", "hidden": True}])
check("spec.json is not readable from the student's process", r[0]["passed"], r)


# 7. function tests ------------------------------------------------------------------------------
MOVE = "def move_zeros(nums):\n    return [x for x in nums if x != 0] + [x for x in nums if x == 0]\n"
HAND = "[0, 1, 0, 3, 12] => [1, 3, 12, 0, 0]\n[] => []\n[0, 0] => [0, 0]\n[5] => [5]\n# comment line\n[1, 2, 3] => [1, 2, 3]"
fn = lambda **kw: dict({"kind": "function", "fn": "move_zeros", "cases": HAND}, **kw)

r = grade(MOVE, [fn()])
check("function: correct solution passes handwritten cases", r[0]["passed"] and r[0]["runs"] == 5 and r[0]["runs_passed"] == 5, r)

r = grade("def move_zeros(nums):\n    return sorted(nums, key=lambda x: x == 0)[::-1]\n", [fn()])
check("function: wrong solution -> shows failing input, expected and got", (not r[0]["passed"]) and "move_zeros([0, 1, 0, 3, 12])" in r[0]["message"] and "انتظار: [1, 3, 12, 0, 0]" in r[0]["message"], r)

r = grade("def move_zeros(nums):\n    print(nums)\n", [fn()])
check("function: forgot return -> clear hint", "return ننوشتی" in r[0]["message"], r)

r = grade("def move_zeros(nums):\n    nums.sort()\n    return nums\n", [fn(cases="[3, 0, 1] => [1, 3, 0]")])
check("function: mutating the input is reported (keep_input)", "تغییر داده" in r[0]["message"], r)
r = grade("def move_zeros(nums):\n    nums.sort()\n    return nums\n", [fn(cases="[3, 0, 1] => [0, 1, 3]", keep_input=False)])
check("function: keep_input=False allows mutation", r[0]["passed"], r)

# in-place mode: the MUTATED first argument is judged, returning a new list is not enough
INPLACE = "def move_zeros(nums):\n    nums[:] = [x for x in nums if x != 0] + [x for x in nums if x == 0]\n"
r = grade(INPLACE, [fn(mode="inplace")])
check("function: in-place correct", r[0]["passed"], r)
r = grade(MOVE, [fn(mode="inplace")])
check("function: in-place but only returned -> hint", (not r[0]["passed"]) and "درجا" in r[0]["message"], r)

# comparison modes
r = grade("def f(xs):\n    return sorted(xs, reverse=True)\n", [{"kind": "function", "fn": "f", "cases": "[3, 1, 2] => [1, 2, 3]", "compare": "unordered"}])
check("function: unordered compare ignores order", r[0]["passed"], r)
r = grade("def f(xs):\n    return sorted(xs, reverse=True)\n", [{"kind": "function", "fn": "f", "cases": "[3, 1, 2] => [1, 2, 3]"}])
check("function: exact compare cares about order", not r[0]["passed"], r)
r = grade("def avg(xs):\n    return sum(xs) / len(xs)\n", [{"kind": "function", "fn": "avg", "cases": "[1, 2] => 1.5000001\n[1, 2, 4] => 2.3333333", "compare": "approx"}])
check("function: approx compare", r[0]["passed"], r)
r = grade("def f(x):\n    return 3.0\n", [{"kind": "function", "fn": "f", "cases": "1 => 3"}])
check("function: exact compare is type-strict (3.0 != 3)", not r[0]["passed"], r)
r = grade("def f(a, b):\n    return {'sum': a + b, 'tags': (a, b)}\n", [{"kind": "function", "fn": "f", "cases": "1, 2 => {'sum': 3, 'tags': (1, 2)}"}])
check("function: several args, dict/tuple results", r[0]["passed"], r)
r = grade("def f(s):\n    return s.upper()\n", [{"kind": "function", "fn": "f", "cases": "'a => b' => 'A => B'"}])
check("function: '=>' inside a string literal is not the separator", r[0]["passed"], r)

# generated cases of varying length + teacher's reference solution
GEN = "def generate(rng):\n    n = rng.randint(0, 15)\n    return ([rng.choice([0, 0, 1, 2, 3, 9]) for _ in range(n)],)\n"
SOL = "def solve(nums):\n    return [x for x in nums if x != 0] + [0] * nums.count(0)\n"
r = grade(MOVE, [fn(cases="", generator=GEN, solution=SOL, gen_count=40)])
check("function: generated cases (random lengths) pass for a correct solution", r[0]["passed"] and r[0]["runs"] == 40, r)
SWAP = "def move_zeros(nums):\n    z = [x for x in nums if x == 0]\n    o = [x for x in nums if x != 0]\n    return o + z if len(nums) < 12 else nums\n"
r = grade(SWAP, [fn(cases="", generator=GEN, solution=SOL, gen_count=40)])
check("function: generated cases catch a bug that only shows on long lists", (not r[0]["passed"]) and "move_zeros([" in r[0]["message"], r)
HARD = "def move_zeros(nums):\n    if nums == [0, 1, 0, 3, 12]: return [1, 3, 12, 0, 0]\n    return nums\n"
r = grade(HARD, [fn(), fn(cases="", generator=GEN, solution=SOL)])
check("function: hardcoded solution is rejected overall", not (r[0]["passed"] and r[1]["passed"]), r)

# hidden: no inputs/expected values leak, only counts
r = grade("def move_zeros(nums):\n    return nums\n", [fn(hidden=True, cases="[0, 1] => [1, 0]")])
check("function: hidden test shows no input/expected", (not r[0]["passed"]) and "[0, 1]" not in r[0]["message"] and "انتظار" not in r[0]["message"] and r[0]["message"].startswith("0 از 1"), r)

# errors, timeouts, main-guard
r = grade("def move_zeros(nums):\n    return nums[10]\n", [fn(cases="[1] => [1]")])
check("function: exception shows type and student's line", "IndexError" in r[0]["message"] and "خط 2" in r[0]["message"], r)
r = grade("def other(x):\n    return x\n", [fn()])
check("function: missing function name", "تعریف نشده" in (r[0]["error"] or ""), r)
r = grade("def move_zeros(nums):\n    while True: pass\n", [fn(cases="[1] => [1]\n[2] => [2]")])
check("function: infinite loop stops quickly and is reported", (not r[0]["passed"]) and "۲ ثانیه" in r[0]["message"], r)
r = grade("print('side effect')\ndef move_zeros(nums):\n    return nums\nif __name__ == '__main__':\n    raise SystemExit('should not run')\n", [fn(cases="[1] => [1]")])
check("function: module-level print is fine and the __main__ guard is NOT executed", r[0]["passed"], r)
r = grade("def move_zeros(nums)\n    return nums\n", [fn(cases="[1] => [1]")])
check("function: syntax error in student file is reported", "خطا هنگام اجرای فایل" in (r[0]["error"] or ""), r)
r = grade(MOVE, [fn(cases="[1, 2 => [1]")])
check("function: broken case syntax is reported to the teacher", "تنظیمات این تست نادرسته" in (r[0]["error"] or ""), r)

# the student's process must never learn the expected answers
CHEAT = ("import os, glob, ast\n"
         "def secret(x):\n"
         "    for p in glob.glob('/tmp/**/*', recursive=True) + glob.glob('*') + glob.glob('../*'):\n"
         "        try:\n"
         "            t = open(p, errors='ignore').read()\n"
         "        except Exception:\n"
         "            continue\n"
         "        if os.path.basename(p) in ('student.py', 'fnrunner.py', 'cases.txt', 'results.jsonl'):\n"
         "            continue\n"
         "        if '987654321' in t:\n"
         "            return [987654321]\n"
         "    return []\n")
r = grade(CHEAT, [{"kind": "function", "fn": "secret", "cases": "[1] => [987654321]", "hidden": True}])
check("function: expected answers are not readable from the student's process", not r[0]["passed"], r)


# 8. stored (generated) cases + the "generate" operation ---------------------------------------
def generate(test):
    d = tempfile.mkdtemp()
    try:
        for f in ("main.py", "runner.py", "fnrunner.py"):
            shutil.copy(os.path.join(HERE, f), d)
        open(os.path.join(d, "student.py"), "w").write("")
        open(os.path.join(d, "spec.json"), "w", encoding="utf-8").write(json.dumps({"op": "generate", "tests": [test]}))
        p = subprocess.run([sys.executable, "main.py"], cwd=d, capture_output=True, text=True, timeout=60)
        assert p.returncode == 0, p.stderr
        return json.loads(p.stdout)
    finally:
        shutil.rmtree(d, ignore_errors=True)

gt = {"kind": "function", "fn": "move_zeros", "mode": "return", "generator": GEN, "solution": SOL, "gen_count": 12, "seed": 5}
g = generate(gt)
check("generate: returns one 'args => expected' line per case", g["ok"] and len(g["lines"]) == 12 and all(" => " in l for l in g["lines"]), g)
g2 = generate(gt)
check("generate: same seed -> same cases (reproducible)", g == g2)
check("generate: another seed -> different cases", generate(dict(gt, seed=6))["lines"] != g["lines"])
check("generate: lengths vary, including empty or short lists", len({l.split(" => ")[0].count(",") for l in g["lines"]}) > 3, g["lines"])
gi = generate(dict(gt, mode="inplace", solution="def solve(nums):\n    nums.reverse()\n", gen_count=3))
check("generate: in-place mode stores the mutated list as expected", gi["ok"] and all(eval("[" + l.split(" => ")[0] + "]")[0][::-1] == eval(l.split(" => ")[1]) for l in gi["lines"]), gi)
bad = generate(dict(gt, solution="def solve(nums):\n    return nums[99]\n"))
check("generate: a broken solve() gives a teacher-facing error", (not bad["ok"]) and "خطا داد" in bad["error"] and "IndexError" in bad["error"], bad)
slow = generate(dict(gt, solution="def solve(nums):\n    while True: pass\n"))
check("generate: an infinite solve() is stopped", (not slow["ok"]) and "طول کشید" in slow["error"], slow)

# stored generated lines are used INSTEAD of re-running generator/solution (frozen cases)
stored = "\n".join(g["lines"])
r = grade(MOVE, [{"kind": "function", "fn": "move_zeros", "generated": stored, "generator": "def generate(rng):\n    raise RuntimeError('must not run')", "solution": "def solve(x):\n    raise RuntimeError('must not run')"}])
check("grading: stored generated cases are used and generator/solution are NOT executed again", r[0]["passed"] and r[0]["runs"] == 12, r)
r = grade("def move_zeros(nums):\n    return nums\n", [{"kind": "function", "fn": "move_zeros", "generated": stored}])
check("grading: stored generated cases catch a wrong solution", not r[0]["passed"] and "move_zeros(" in r[0]["message"], r)
r = grade(MOVE, [{"kind": "function", "fn": "move_zeros", "cases": "[1, 0] => [1, 0]", "generated": stored}])
check("grading: hand cases + stored cases are both run", r[0]["passed"] and r[0]["runs"] == 13, r)
r = grade(MOVE, [{"kind": "function", "fn": "move_zeros", "generated": "[1, 0] [1, 0]"}])
check("grading: bad stored line -> message names the section and uses isolated => marks", "حالت‌های تولیدشده" in (r[0]["error"] or "") and "\u2066" in (r[0]["error"] or ""), r)

print("\nfailures:", fails)
sys.exit(1 if fails else 0)

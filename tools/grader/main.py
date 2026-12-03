# Server-side grader: runs on the code executor (Piston / Vercel Sandbox) in ONE process.
# Reads spec.json (then deletes it, so student code can never read hidden tests or checkers),
# runs the student's program once per test (or several times for "checker" tests) in a child
# process with limits, judges the results and prints one JSON document on stdout.
import ast, copy, json, math, os, re, shutil, signal, subprocess, sys, tempfile, time
from collections import Counter

try:
    import resource
except Exception:  # pragma: no cover
    resource = None

BASE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE, "spec.json"), encoding="utf-8") as fh:
    SPEC = json.load(fh)
os.remove(os.path.join(BASE, "spec.json"))

WORK = tempfile.mkdtemp(prefix="grade_")
shutil.move(os.path.join(BASE, "runner.py"), os.path.join(WORK, "runner.py"))
shutil.move(os.path.join(BASE, "fnrunner.py"), os.path.join(WORK, "fnrunner.py"))
shutil.move(os.path.join(BASE, "student.py"), os.path.join(WORK, "student.py"))

TIMEOUT = float(SPEC.get("timeout", 3))
DEADLINE = time.time() + float(SPEC.get("budget", 30))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
INT_FUNCS = ("randint", "randrange", "choice")
FLOAT_FUNCS = ("random", "uniform")
MAX_TEXT = 2000


def norm(s):
    s = ANSI.sub("", s or "").replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(l.rstrip() for l in s.split("\n")).strip("\n")


def clip(s):
    s = s or ""
    return s if len(s) <= MAX_TEXT else s[:MAX_TEXT] + "…"


def parse_random(text, default_seed):
    """'seed: 7' / 'randint: 4, 2, 6' / 'choice: 0, 1' (choice values are INDEXES) / 'random: 0.3, 0.9'."""
    seed, script = default_seed, {}
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip().lower()
        vals = [x for x in re.split(r"[,\s،]+", v.strip()) if x]
        if k == "seed":
            seed = int(vals[0])
        elif k in INT_FUNCS:
            script[k] = [int(x) for x in vals]
        elif k in FLOAT_FUNCS:
            script[k] = [float(x) for x in vals]
        else:
            raise ValueError("تابع %r قابل‌تنظیم نیست (randint, randrange, choice, random, uniform)" % k)
    return script, seed


def stdin_text(inp):
    lines = (inp or "").split("\n")
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines) + "\n" if lines else ""


def _limits_for(fsize):
    def apply():
        if resource:
            try:
                resource.setrlimit(resource.RLIMIT_FSIZE, (fsize, fsize))
                resource.setrlimit(resource.RLIMIT_AS, (768 * 1024 * 1024, 768 * 1024 * 1024))
            except Exception:
                pass
    return apply


def run_once(stdin, seed, script, timeout, script_name="runner.py", extra_env=None, fsize=2_000_000):
    out_p, err_p, tr_p = (os.path.join(WORK, n) for n in ("out.txt", "err.txt", "trace.json"))
    for p in (tr_p,):
        if os.path.exists(p):
            os.remove(p)
    env = dict(os.environ, G_SEED=str(seed), G_RANDOM=json.dumps(script), G_TRACE=tr_p, PYTHONUNBUFFERED="1", **(extra_env or {}))
    timed_out = False
    code = None
    with open(out_p, "wb") as fo, open(err_p, "wb") as fe:
        try:
            p = subprocess.run([sys.executable, script_name], input=stdin.encode("utf-8"), stdout=fo, stderr=fe,
                               cwd=WORK, env=env, timeout=timeout, preexec_fn=_limits_for(fsize) if resource else None)
            code = p.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
    rd = lambda p: open(p, "rb").read(2_100_000).decode("utf-8", "replace")
    try:
        trace = json.load(open(tr_p, encoding="utf-8"))
    except Exception:
        trace = []
    stderr = rd(err_p)
    too_big = code is not None and code < 0 and -code == 25  # SIGXFSZ
    return {"stdout": rd(out_p).replace("\r\n", "\n"), "stderr": stderr, "code": code, "timeout": timed_out,
            "too_big": too_big, "trace": trace}


def run_error(r):
    if r["timeout"]:
        return "اجرا بیش از حد طول کشید (احتمالاً حلقه‌ی بی‌پایان)"
    if r["too_big"]:
        return "خروجی برنامه خیلی زیاد شد"
    if r["code"] not in (0, None):
        if r["code"] < 0:
            return "برنامه با سیگنال %d متوقف شد (حافظه یا زمان)" % -r["code"]
        return r["stderr"].rstrip() or "خطای اجرا"
    return None


def last_line(msg):
    ls = [l for l in (msg or "").strip().split("\n") if l.strip()]
    return ls[-1] if ls else ""


class Ctx:
    def __init__(self, stdin, stdout, calls, run, seed):
        self.stdin, self.stdout, self.calls, self.run, self.seed = stdin, stdout, calls, run, seed
        self.lines = [l.rstrip() for l in norm(stdout).split("\n")] if norm(stdout) else []

    def calls_of(self, fn):
        return [c for c in self.calls if c["fn"] == fn]

    def results_of(self, fn):
        return [c["result"] for c in self.calls_of(fn)]

    def numbers(self):
        return [float(x) if ("." in x) else int(x) for x in re.findall(r"-?\d+(?:\.\d+)?", self.stdout)]

    def fail(self, msg):
        raise AssertionError(msg)


def load_checker(src):
    ns = {"__name__": "checker"}
    exec(compile(src, "<checker>", "exec"), ns)
    if not callable(ns.get("check")) and not callable(ns.get("check_all")):
        raise ValueError("تابع check(ctx) یا check_all(ctxs) تعریف نشده")
    return ns


def judge_checker_result(r):
    if r is False:
        return "خروجی با شرط تست نمی‌خونه"
    return None


# ---------------------------------------------------------------------------------------------
# Function tests: the student writes a function; we call it with several argument tuples (handwritten
# "args => expected" lines and/or generated by the teacher's generate(rng) + solve(*args)) and compare.
# ---------------------------------------------------------------------------------------------
def lit(text):
    text = text.strip()
    if text == "set()":
        return set()
    return ast.literal_eval(text)


def split_arrow(line):
    """Split 'args => expected' at the first '=>' that is not inside a string literal."""
    quote = None
    i = 0
    while i < len(line):
        c = line[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = None
        elif c in "\"'":
            quote = c
        elif line.startswith("=>", i):
            return line[:i], line[i + 2:]
        i += 1
    raise ValueError("علامت \u2066=>\u2069 پیدا نشد (قالب هر خط: \u2066args => expected\u2069)")


def parse_args(text):
    text = text.strip()
    if not text:
        return ()
    return ast.literal_eval("(" + text + ",)")


class _Timeout(Exception):
    pass


def _call_limited(seconds, fn, *a):
    def h(sig, frm):
        raise _Timeout()
    old = signal.signal(signal.SIGALRM, h)
    try:
        signal.setitimer(signal.ITIMER_REAL, seconds)
        return fn(*a)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def teacher_ns(src, what):
    ns = {"__name__": what}
    exec(compile(src, "<%s>" % what, "exec"), ns)
    return ns


def build_cases(t, mode):
    """-> list of (args_tuple, expected_value, origin); raises ValueError with a teacher-facing message."""
    import random as _random
    cases = []
    # Handwritten lines and the stored (already generated) lines use the same "args => expected" format.
    for label, origin, text in (("حالت‌ها", "hand", t.get("cases")), ("حالت‌های تولیدشده", "gen", t.get("generated"))):
        for n, raw in enumerate((text or "").splitlines(), 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            try:
                a, e = split_arrow(line)
                cases.append((parse_args(a), lit(e), origin))
            except Exception as ex:
                raise ValueError("خط %d از «%s»: %s" % (n, label, ex))
    gen_src, sol_src = (t.get("generator") or "").strip(), (t.get("solution") or "").strip()
    # Stored generated cases win: they are frozen, visible to the teacher, and need no solve() at grading time.
    if (gen_src or sol_src) and not (t.get("generated") or "").strip():
        if not (gen_src and sol_src):
            raise ValueError("برای تولید خودکار هم generate(rng) و هم solve(*args) لازمه")
        try:
            gen = teacher_ns(gen_src, "generator").get("generate")
            sol = teacher_ns(sol_src, "solution").get("solve")
        except Exception as ex:
            raise ValueError("کد generator/solution اجرا نشد: %s" % ex)
        if not callable(gen) or not callable(sol):
            raise ValueError("تابع generate(rng) یا solve(*args) تعریف نشده")
        count = max(1, min(int(t.get("gen_count") or 20), 100))
        base = int(t.get("seed", 1))
        for k in range(count):
            try:
                args = _call_limited(2, gen, _random.Random(base * 1000 + k))
                args = args if isinstance(args, tuple) else (args,)
                a_copy = copy.deepcopy(args)
                ret = _call_limited(3, sol, *a_copy)
                exp = a_copy[0] if mode == "inplace" else ret
                lit(repr(args)), lit(repr(exp))  # plain literals only: they travel to the student's process as text
            except _Timeout:
                raise ValueError("generate یا solve برای حالت %d بیش از حد طول کشید" % (k + 1))
            except Exception as ex:
                raise ValueError("generate/solve برای حالت %d خطا داد: %s: %s" % (k + 1, type(ex).__name__, ex))
            cases.append((args, exp, "gen"))
    if not cases:
        raise ValueError("هیچ حالتی تعریف نشده (نه خطی به شکل \u2066args => expected\u2069 و نه generator)")
    if len(cases) > 200:
        raise ValueError("تعداد حالت‌ها بیش از ۲۰۰ است")
    return cases


def strict_eq(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(strict_eq(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(strict_eq(a[k], b[k]) for k in a)
    return a == b


def approx_eq(a, b, tol):
    num = (int, float)
    if isinstance(a, num) and isinstance(b, num) and not isinstance(a, bool) and not isinstance(b, bool):
        return math.isclose(a, b, rel_tol=tol, abs_tol=tol)
    if type(a) is not type(b):
        return False
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(approx_eq(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(approx_eq(a[k], b[k], tol) for k in a)
    return a == b


def values_match(got, exp, compare, tol):
    if compare == "unordered" and isinstance(got, (list, tuple, set)) and isinstance(exp, (list, tuple, set)):
        return Counter(map(repr, got)) == Counter(map(repr, exp))
    if compare == "approx":
        return approx_eq(got, exp, tol)
    return strict_eq(got, exp)


def short(x, n=120):
    s = x if isinstance(x, str) else repr(x)
    return s if len(s) <= n else s[:n] + "…"


def grade_function(t, base):
    name = (t.get("fn") or "").strip()
    if not re.fullmatch(r"[A-Za-z_]\w*", name):
        base["error"] = "نام تابع این تست نادرسته"
        return base
    mode = "inplace" if t.get("mode") == "inplace" else "return"
    compare = t.get("compare") if t.get("compare") in ("unordered", "approx") else "exact"
    tol = float(t.get("tol") or 1e-6)
    keep_input = mode == "return" and t.get("keep_input", True) is not False
    hide = bool(t.get("hidden"))
    try:
        cases = build_cases(t, mode)
    except Exception as e:
        base["error"] = "تنظیمات این تست نادرسته: %s" % e
        return base
    n = len(cases)
    base["runs"] = n
    cases_p, res_p = os.path.join(WORK, "cases.txt"), os.path.join(WORK, "results.jsonl")
    with open(cases_p, "w", encoding="utf-8") as fh:
        fh.write("\n".join(repr(c[0]) for c in cases) + "\n")
    timeout = max(1.0, min(5 + 0.05 * n, DEADLINE - time.time()))
    r = run_once("", 1, {}, timeout, script_name="fnrunner.py", fsize=40_000_000,
                 extra_env={"G_FN": name, "G_CASES": cases_p, "G_RESULTS": res_p, "G_CASE_SECONDS": str(t.get("case_seconds") or 2)})
    try:
        results = [json.loads(l) for l in open(res_p, encoding="utf-8") if l.strip()]
    except Exception:
        results = []
    if results and results[0].get("fatal"):
        base["error"] = results[0]["fatal"]
        return base
    if not results and (r["timeout"] or r["code"] not in (0, None)):
        base["error"] = run_error(r)
        return base

    fails, passed = [], 0
    for idx, (args, exp, origin) in enumerate(cases):
        res = results[idx] if idx < len(results) else None
        call = "%s(%s)" % (name, ", ".join(short(a, 60) for a in args))
        if res is None:
            fails.append((call, None, "اجرا نشد (زمان تموم شد)"))
            continue
        if res.get("timeout"):
            fails.append((call, None, "بیش از ۲ ثانیه طول کشید (حلقه‌ی بی‌پایان یا الگوریتم خیلی کند)"))
            continue
        if res.get("error"):
            fails.append((call, None, res["error"]))
            continue
        try:
            ret, after, before = lit(res["ret"]), lit(res["args"]), lit(res["before"])
        except Exception:
            fails.append((call, None, "خروجی تابع از نوع پشتیبانی‌نشده است (فقط عدد، رشته، لیست، تاپل، دیکشنری، مجموعه، None)"))
            continue
        got = after[0] if (mode == "inplace" and after) else ret
        if keep_input and not strict_eq(after, before):
            fails.append((call, None, "تابع لیست/داده‌ی ورودی رو تغییر داده؛ باید یک کپی بسازی و همون رو برگردونی"))
        elif values_match(got, exp, compare, tol):
            passed += 1
        else:
            hint = ""
            if mode == "return" and ret is None and exp is not None:
                hint = " (None برگشت داده شد؛ شاید return ننوشتی یا فقط print کردی)"
            elif mode == "inplace" and values_match(ret, exp, compare, tol):
                hint = " (لیست ورودی باید درجا تغییر کنه؛ فقط return کردن کافی نیست)"
            fails.append((call, (exp, got), hint))

    base["runs_passed"] = passed
    base["passed"] = passed == n
    if not base["passed"]:
        head = "%d از %d حالت درست بود" % (passed, n)
        if hide:
            extra = [f[2] for f in fails if f[1] is None and f[2]][:1]
            base["message"] = head + ("\n" + extra[0] if extra else "")
        else:
            lines = []
            for call, ev, note in fails[:3]:
                if ev is None:
                    lines.append("%s → %s" % (call, note))
                else:
                    lines.append("%s | انتظار: %s | خروجی تو: %s%s" % (call, short(ev[0]), short(ev[1]), note))
            base["message"] = head + "\n" + "\n".join(lines)
    return base


def grade_test(i, t):
    hidden = bool(t.get("hidden")) or t.get("kind") == "checker"
    base = {"id": i, "kind": t.get("kind", "exact"), "hidden": bool(t.get("hidden")), "passed": False,
            "input": "" if (t.get("hidden") or t.get("kind") == "function") else t.get("input", ""), "expected": "" if (t.get("hidden") or t.get("kind") in ("checker", "function")) else t.get("expected", ""),
            "actual": "", "error": None, "message": "", "runs": 1, "runs_passed": 0}
    if time.time() > DEADLINE:
        base["error"] = "زمان کل تصحیح تموم شد"
        return base
    try:
        script, seed = parse_random(t.get("random", ""), int(t.get("seed", 1)))
    except Exception as e:
        base["error"] = "تنظیمات random این تست نادرسته: %s" % e
        return base
    stdin = stdin_text(t.get("input", ""))

    if t.get("kind") == "function":
        return grade_function(t, base)

    if t.get("kind") != "checker":
        r = run_once(stdin, seed, script, TIMEOUT)
        err = run_error(r)
        out = r["stdout"].rstrip("\n") if r["stdout"].endswith("\n") else r["stdout"]
        base["runs_passed"] = 0
        if err:
            base["error"] = last_line(err) if t.get("hidden") else err
            base["actual"] = "" if t.get("hidden") else clip("Error: " + err)
            return base
        base["passed"] = norm(out) == norm(t.get("expected", ""))
        base["runs_passed"] = 1 if base["passed"] else 0
        base["actual"] = "" if t.get("hidden") else clip(out or "(بدون خروجی)")
        return base

    # ---- checker test: run N times with different seeds, every run must satisfy check(ctx) ----
    runs = max(1, min(int(t.get("runs", 5) or 5), 20))
    base["runs"] = runs
    try:
        ns = load_checker(t.get("checker", ""))
    except Exception as e:
        base["error"] = "خطا در چک‌کننده‌ی این تست (به معلم اطلاع بده): %s" % clip(last_line(str(e)) or repr(e))[:200]
        return base
    ctxs = []
    for k in range(runs):
        if time.time() > DEADLINE:
            base["error"] = "زمان کل تصحیح تموم شد"
            return base
        r = run_once(stdin, seed + k, script, TIMEOUT)
        err = run_error(r)
        if err:
            base["error"] = last_line(err)
            base["actual"] = clip(r["stdout"])
            base["message"] = "اجرای %d از %d با خطا مواجه شد" % (k + 1, runs)
            return base
        ctx = Ctx(t.get("input", ""), r["stdout"], r["trace"], k, seed + k)
        ctxs.append(ctx)
        try:
            res = ns["check"](ctx) if callable(ns.get("check")) else True
            bad = judge_checker_result(res)
            if bad:
                raise AssertionError(bad)
        except AssertionError as e:
            base["message"] = "اجرای %d از %d: %s" % (k + 1, runs, str(e) or "شرط تست برقرار نیست")
            base["actual"] = clip(r["stdout"])
            return base
        except Exception as e:
            base["error"] = "خطا در چک‌کننده (به معلم اطلاع بده): %s" % clip(last_line("%s: %s" % (type(e).__name__, e)))[:200]
            return base
        base["runs_passed"] += 1
    if callable(ns.get("check_all")):
        try:
            res = ns["check_all"](ctxs)
            bad = judge_checker_result(res)
            if bad:
                raise AssertionError(bad)
        except AssertionError as e:
            base["message"] = "بررسی کلی اجراها: %s" % (str(e) or "شرط تست برقرار نیست")
            base["actual"] = clip(ctxs[-1].stdout)
            return base
        except Exception as e:
            base["error"] = "خطا در چک‌کننده (به معلم اطلاع بده): %s" % clip(last_line("%s: %s" % (type(e).__name__, e)))[:200]
            return base
    base["passed"] = True
    base["actual"] = clip(ctxs[-1].stdout)
    return base


if SPEC.get("op") == "generate":
    # Used by the exercise form ("تولید حالت‌ها"): run generate(rng) + solve(*args) and return the cases as text lines.
    t = dict(SPEC["tests"][0], cases="", generated="")
    try:
        built = build_cases(t, "inplace" if t.get("mode") == "inplace" else "return")
        lines = ["%s => %r" % (", ".join(repr(a) for a in args), exp) for args, exp, _ in built]
        sys.stdout.write(json.dumps({"ok": True, "lines": lines}, ensure_ascii=False))
    except Exception as e:
        sys.stdout.write(json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False))
    sys.exit(0)

results = []
for idx, test in enumerate(SPEC["tests"]):
    try:
        results.append(grade_test(idx, test))
    except Exception as e:  # never let one broken test kill the whole grading
        results.append({"id": idx, "kind": test.get("kind", "exact"), "hidden": bool(test.get("hidden")), "passed": False,
                        "input": "", "expected": "", "actual": "", "error": "خطای داخلی تصحیح: %s" % e,
                        "message": "", "runs": 1, "runs_passed": 0})
sys.stdout.write(json.dumps({"results": results}, ensure_ascii=False))

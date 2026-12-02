# Runs the student's FUNCTION against a list of argument tuples (function tests).
# It only ever receives the ARGUMENTS (cases.txt), never the expected answers: those stay in the grader
# process (main.py), which compares the results this script writes to G_RESULTS.
import sys, os, json, ast, signal, builtins, traceback

name = os.environ["G_FN"]
cases_path = os.environ["G_CASES"]
results_path = os.environ["G_RESULTS"]
CASE_SECONDS = float(os.environ.get("G_CASE_SECONDS", "2"))


class CaseTimeout(BaseException):
    pass


def _on_alarm(signum, frame):
    raise CaseTimeout()


signal.signal(signal.SIGALRM, _on_alarm)


def _input(prompt=""):
    raise EOFError("input() در تست تابع قابل استفاده نیست؛ تابع باید با آرگومان‌هایش کار کند")


builtins.input = _input
out = open(results_path, "w", encoding="utf-8")


def emit(obj):
    out.write(json.dumps(obj, ensure_ascii=False) + "\n")
    out.flush()


def describe(e):
    """'ValueError: msg (خط 3)' — the line is the last frame that belongs to the student's file."""
    line = None
    for fr in traceback.extract_tb(e.__traceback__):
        if fr.filename == "<cell>":
            line = fr.lineno
    msg = "%s: %s" % (type(e).__name__, e)
    msg = msg if len(msg) <= 200 else msg[:200] + "…"
    return msg + (" (خط %d)" % line if line else "")


src = open("student.py", encoding="utf-8").read()
g = {"__name__": "student"}  # not "__main__": an if __name__ == "__main__" block must not run
try:
    exec(compile(src, "<cell>", "exec"), g)
except BaseException as e:
    emit({"fatal": "خطا هنگام اجرای فایل: " + describe(e)})
    sys.exit(0)
fn = g.get(name)
if not callable(fn):
    emit({"fatal": "تابعی به نام «%s» تعریف نشده" % name})
    sys.exit(0)

for line in open(cases_path, encoding="utf-8"):
    if not line.strip():
        continue
    args = ast.literal_eval(line)
    before = repr(args)
    try:
        signal.setitimer(signal.ITIMER_REAL, CASE_SECONDS)
        ret = fn(*args)
        signal.setitimer(signal.ITIMER_REAL, 0)
    except CaseTimeout:
        emit({"timeout": True})
        break  # fail fast: the remaining cases would just time out too
    except BaseException as e:
        signal.setitimer(signal.ITIMER_REAL, 0)
        emit({"error": describe(e)})
        continue
    r, a = repr(ret), repr(args)
    if len(r) > 1_000_000 or len(a) > 1_000_000:
        emit({"error": "خروجی تابع خیلی بزرگه"})
        continue
    emit({"ret": r, "args": a, "before": before})
out.close()

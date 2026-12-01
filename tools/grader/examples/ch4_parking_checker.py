# سوال ۱ فصل ۴ — پارکینگ هوشمند. این کد رو توی «چک‌کننده»ی تست (نوع: شبیه‌سازی/random) بذار؛ تعداد اجرا: ۲۰
# هیچ‌چیز به ترتیب فراخوانی random وابسته نیست؛ فقط ناوردایی‌هایی چک می‌شن که برای هر راه‌حل درستی برقرارن.
import re

HOURS, CAP, MAX_ARR, MIN_STAY, MAX_STAY, PRICE = 8, 6, 3, 1, 4, 20
LABELS = ["Total admitted cars", "Total rejected cars", "Total exited cars", "Cars still parked",
          "Total revenue", "Average occupancy", "Maximum occupancy", "Maximum capacity utilization"]


def _parse(ctx):
    L = ctx.lines
    assert len(L) == 2 + HOURS + len(LABELS), "خروجی باید %d خط باشه ولی %d خط چاپ کردی" % (2 + HOURS + len(LABELS), len(L))
    assert L[0] == "Simulation duration: %d hours" % HOURS, "خط اول درست نیست"
    assert L[1] == "Parking capacity: %d" % CAP, "خط دوم درست نیست"
    arrived, parked = [], []
    for h in range(1, HOURS + 1):
        m = re.fullmatch(r"Hour %d: (\d+) cars? arrived, (\d+) cars? parked" % h, L[1 + h])
        assert m, "قالب خط ساعت %d درست نیست" % h
        arrived.append(int(m.group(1)))
        parked.append(int(m.group(2)))
    vals = {}
    for i, label in enumerate(LABELS):
        line = L[2 + HOURS + i]
        assert line.startswith(label + ": "), "خط «%s» پیدا نشد یا ترتیبش اشتباهه" % label
        vals[label] = line[len(label) + 2:]
    return arrived, parked, vals


def check(ctx):
    arrived, parked, v = _parse(ctx)
    assert len(ctx.calls) >= HOURS, "به‌نظر می‌رسه از random استفاده نکردی"
    assert all(0 <= a <= MAX_ARR for a in arrived), "تعداد ورودی هر ساعت باید بین ۰ و %d باشه" % MAX_ARR
    assert all(0 <= p <= CAP for p in parked), "تعداد خودروهای داخل پارکینگ از ظرفیت بیشتر شده"
    prev = 0
    for h in range(HOURS):
        assert parked[h] <= prev + arrived[h], "ساعت %d: بیشتر از (قبلی + واردشده) خودرو توی پارکینگ‌ه" % (h + 1)
        prev = parked[h]
    adm, rej, ex, still = (int(v[k]) for k in LABELS[:4])
    assert adm + rej == sum(arrived), "پذیرفته‌شده + ردشده باید برابر مجموع درخواست‌های ورود باشه"
    assert ex + still == adm, "خارج‌شده + باقی‌مانده باید برابر پذیرفته‌شده‌ها باشه (خودروهای باقی‌مانده خارج‌شده حساب نمی‌شن)"
    assert still == parked[-1], "باقی‌مانده‌ها باید برابر تعداد داخل پارکینگ در ساعت آخر باشه"
    rev = int(v["Total revenue"])
    assert rev % PRICE == 0, "درآمد باید مضرب هزینه‌ی ساعتی باشه"
    assert ex * MIN_STAY * PRICE <= rev <= ex * MAX_STAY * PRICE, "درآمد با تعداد خودروهای خارج‌شده و مدت توقف ۱ تا ۴ ساعت نمی‌خونه (فقط خودروهای خارج‌شده درآمد دارن)"
    avg = sum(parked) / HOURS
    assert re.fullmatch(r"\d+\.\d\d", v["Average occupancy"]) and abs(float(v["Average occupancy"]) - avg) <= 0.0051, "میانگین اشغال اشتباهه (انتظار: %.2f)" % avg
    assert v["Maximum occupancy"] == str(max(parked)), "حداکثر اشغال اشتباهه"
    util = max(parked) / CAP * 100
    assert re.fullmatch(r"\d+\.\d\d%", v["Maximum capacity utilization"]) and abs(float(v["Maximum capacity utilization"][:-1]) - util) <= 0.0051, "درصد استفاده از ظرفیت اشتباهه (انتظار: %.2f%%)" % util


def check_all(ctxs):
    assert len({c.stdout for c in ctxs}) > 1, "خروجی توی همه‌ی اجراها یکسانه؛ مقدارها رو ثابت ننویس"
    seen = set()
    for c in ctxs:
        seen.update(_parse(c)[0])
    assert 0 in seen and MAX_ARR in seen, "ورودی ساعتی باید همه‌ی مقدارهای ۰ تا %d رو بتونه بگیره" % MAX_ARR

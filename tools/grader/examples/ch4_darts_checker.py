# سوال ۲ فصل ۴ — بازی دارت. چک‌کننده‌ی تست (نوع: شبیه‌سازی/random)؛ تعداد اجرا: ۲۰
# توجه: در صورت سؤال مجموع احتمال‌ها ۸۵٪ شده؛ این چک‌کننده امتیاز ۰ رو هم مجاز می‌دونه (۱۵٪ باقی‌مانده = پرتاب خطا).
import re

OK_POINTS = (0, 10, 25, 50)


def _parse(ctx):
    L = ctx.lines
    assert len(L) == 3, "خروجی باید دقیقاً سه خط باشه (الان %d خط)" % len(L)
    totals, throws_all = [], []
    for i in (1, 2):
        m = re.fullmatch(r"%d: (\d+(?: \+ \d+)+) = (\d+)" % i, L[i - 1])
        assert m, "قالب خط %d درست نیست؛ باید مثل «%d: 25 + 50 + 10 = 85» باشه" % (i, i)
        terms = [int(x) for x in m.group(1).split(" + ")]
        throws = terms[:3]
        assert all(t in OK_POINTS for t in throws), "امتیاز هر پرتاب باید ۵۰، ۲۵ یا ۱۰ باشه (یا ۰ برای پرتاب خطا)"
        if sum(throws) > 50:
            assert len(terms) == 4 and terms[3] == 10, "مجموع پرتاب‌ها بیشتر از ۵۰ شده؛ جایزه‌ی ۱۰ باید چهارمین جمعوند باشه"
        else:
            assert len(terms) == 3, "جایزه فقط وقتی مجموع پرتاب‌ها «بیشتر از» ۵۰ باشه داده می‌شه"
        assert sum(terms) == int(m.group(2)), "حاصل جمع اشتباهه"
        totals.append(int(m.group(2)))
        throws_all += throws
    return totals, throws_all, L[2]


def check(ctx):
    totals, _, last = _parse(ctx)
    want = "Winner: 1" if totals[0] > totals[1] else "Winner: 2" if totals[1] > totals[0] else "Draw"
    assert last == want, "برنده درست اعلام نشده (انتظار: %s)" % want
    assert len(ctx.calls) >= 6, "برای ۶ پرتاب باید از random استفاده کنی"


def check_all(ctxs):
    # بررسی آماریِ خشن (۱۲۰ پرتاب): جلوی hardcode و اشتباه‌های فاحش رو می‌گیره، نه اختلاف‌های ریز احتمال
    pts = [t for c in ctxs for t in _parse(c)[1]]
    n50, n25, n10 = pts.count(50), pts.count(25), pts.count(10)
    assert n50 > n25 > n10 > 0, "فراوانی امتیازها با احتمال‌های ۵۰٪ / ۲۵٪ / ۱۰٪ نمی‌خونه"
    assert 45 <= n50 <= 85, "احتمال امتیاز ۵۰ به‌نظر درست نیست"
    assert len({c.stdout for c in ctxs}) > 1, "خروجی توی همه‌ی اجراها یکسانه؛ مقدارها رو ثابت ننویس"

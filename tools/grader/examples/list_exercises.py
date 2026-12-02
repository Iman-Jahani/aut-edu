"""Ready-to-use LIST exercises for function tests. Each entry has the statement, the test settings (paste into the
form: function name, mode, compare, cases, generator, solution) and a correct + a typical wrong student solution.
Verified by test_list_exercises.py."""

EXERCISES = {
    "rotate_left": {
        "statement": "تابع rotate_left(nums, k) لیست را k خانه به چپ بچرخاند و لیست جدید برگرداند (ورودی نباید تغییر کند). k می‌تواند از طول لیست بزرگ‌تر باشد.",
        "fn": "rotate_left", "mode": "return", "compare": "exact",
        "cases": "[1, 2, 3, 4, 5], 2 => [3, 4, 5, 1, 2]\n[], 3 => []\n[7], 10 => [7]\n[1, 2, 3], 3 => [1, 2, 3]\n[1, 2, 3], 4 => [2, 3, 1]",
        "generator": "def generate(rng):\n    n = rng.randint(0, 12)\n    return ([rng.randint(-9, 9) for _ in range(n)], rng.randint(0, 30))",
        "solution": "def solve(nums, k):\n    if not nums:\n        return []\n    k %= len(nums)\n    return nums[k:] + nums[:k]",
        "correct": "def rotate_left(nums, k):\n    if len(nums) == 0:\n        return []\n    k = k % len(nums)\n    return nums[k:] + nums[:k]\n",
        "wrong": "def rotate_left(nums, k):\n    return nums[k:] + nums[:k]\n",  # forgets k > len and empty list handling
    },
    "swap_ends": {
        "statement": "تابع swap_ends(nums) اولین و آخرین عضو لیست را جابه‌جا کند. تغییر باید روی همان لیست ورودی انجام شود (درجا).",
        "fn": "swap_ends", "mode": "inplace", "compare": "exact",
        "cases": "[1, 2, 3, 4] => [4, 2, 3, 1]\n[] => []\n[5] => [5]\n[1, 2] => [2, 1]",
        "generator": "def generate(rng):\n    return ([rng.randint(0, 99) for _ in range(rng.randint(0, 15))],)",
        "solution": "def solve(nums):\n    if len(nums) > 1:\n        nums[0], nums[-1] = nums[-1], nums[0]",
        "correct": "def swap_ends(nums):\n    if len(nums) > 1:\n        nums[0], nums[-1] = nums[-1], nums[0]\n",
        "wrong": "def swap_ends(nums):\n    if len(nums) > 1:\n        return [nums[-1]] + nums[1:-1] + [nums[0]]\n",  # returns a new list instead of changing in place
    },
    "interleave": {
        "statement": "تابع interleave(a, b) دو لیست با طول‌های دلخواه را یکی‌درمیان ترکیب کند و بقیه‌ی لیست بلندتر را به آخر اضافه کند.",
        "fn": "interleave", "mode": "return", "compare": "exact",
        "cases": "[1, 2, 3], ['a', 'b'] => [1, 'a', 2, 'b', 3]\n[], [] => []\n[], [1, 2] => [1, 2]\n[1], [2] => [1, 2]",
        "generator": "def generate(rng):\n    return ([rng.randint(0, 9) for _ in range(rng.randint(0, 8))], [rng.randint(10, 19) for _ in range(rng.randint(0, 8))])",
        "solution": "def solve(a, b):\n    out = []\n    for i in range(max(len(a), len(b))):\n        if i < len(a):\n            out.append(a[i])\n        if i < len(b):\n            out.append(b[i])\n    return out",
        "correct": "def interleave(a, b):\n    out = []\n    for i in range(max(len(a), len(b))):\n        if i < len(a):\n            out.append(a[i])\n        if i < len(b):\n            out.append(b[i])\n    return out\n",
        "wrong": "def interleave(a, b):\n    out = []\n    for x, y in zip(a, b):\n        out += [x, y]\n    return out\n",  # drops the tail of the longer list
    },
    "unique_in_order": {
        "statement": "تابع unique_in_order(items) عضوهای تکراری را حذف کند و ترتیب اولین دیده‌شدن را حفظ کند. لیست ورودی تغییر نکند.",
        "fn": "unique_in_order", "mode": "return", "compare": "exact",
        "cases": "[3, 1, 3, 2, 1] => [3, 1, 2]\n[] => []\n['a', 'a', 'a'] => ['a']",
        "generator": "def generate(rng):\n    return ([rng.randint(0, 6) for _ in range(rng.randint(0, 14))],)",
        "solution": "def solve(items):\n    seen, out = set(), []\n    for x in items:\n        if x not in seen:\n            seen.add(x)\n            out.append(x)\n    return out",
        "correct": "def unique_in_order(items):\n    out = []\n    for x in items:\n        if x not in out:\n            out.append(x)\n    return out\n",
        "wrong": "def unique_in_order(items):\n    return sorted(set(items))\n",  # loses the order
    },
}

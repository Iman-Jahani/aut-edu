"""Student-style solutions with DIFFERENT random-call orders (correct ones) and typical mistakes (wrong ones)."""

PARKING_COMMON_TAIL = '''
print(f"Total admitted cars: {admitted}")
print(f"Total rejected cars: {rejected}")
print(f"Total exited cars: {exited}")
print(f"Cars still parked: {STILL}")
print(f"Total revenue: {revenue}")
print(f"Average occupancy: {sum(hist)/8:.2f}")
print(f"Maximum occupancy: {max(hist)}")
print(f"Maximum capacity utilization: {max(hist)/6*100:.2f}%")
'''

# A: cars leave at the START of the hour; duration is drawn only for admitted cars
PARKING_A = '''
import random
print("Simulation duration: 8 hours")
print("Parking capacity: 6")
cars = []
admitted = rejected = exited = revenue = 0
hist = []
for hour in range(1, 9):
    keep = []
    for dep, dur in cars:
        if dep == hour:
            exited += 1
            revenue += dur * 20
        else:
            keep.append((dep, dur))
    cars = keep
    n = random.randint(0, 3)
    for _ in range(n):
        if len(cars) < 6:
            dur = random.randint(1, 4)
            cars.append((hour + dur, dur))
            admitted += 1
        else:
            rejected += 1
    hist.append(len(cars))
    print(f"Hour {hour}: {n} {'car' if n == 1 else 'cars'} arrived, {len(cars)} cars parked")
STILL = len(cars)
''' + PARKING_COMMON_TAIL

# B: all arrival counts drawn up-front, a duration drawn for EVERY arriving car (even rejected), cars leave at the END of their last hour
PARKING_B = '''
import random
arrivals = [random.randint(0, 3) for _ in range(8)]
print("Simulation duration: 8 hours")
print("Parking capacity: 6")
cars = []
admitted = rejected = exited = revenue = 0
hist = []
for hour in range(1, 9):
    n = arrivals[hour - 1]
    for _ in range(n):
        dur = random.randint(1, 4)
        if len(cars) < 6:
            cars.append((hour + dur - 1, dur))
            admitted += 1
        else:
            rejected += 1
    keep = []
    for dep, dur in cars:
        if dep == hour:
            exited += 1
            revenue += dur * 20
        else:
            keep.append((dep, dur))
    cars = keep
    hist.append(len(cars))
    print(f"Hour {hour}: {n} cars arrived, {len(cars)} cars parked")
STILL = len(cars)
''' + PARKING_COMMON_TAIL

# C: float-based random() and randrange, minutes-free; arrivals drawn with int(random()*4)
PARKING_C = '''
import random
print("Simulation duration: 8 hours")
print("Parking capacity: 6")
cars = []
admitted = rejected = exited = revenue = 0
hist = []
for hour in range(1, 9):
    cars2 = []
    for dep, dur in cars:
        if dep <= hour:
            exited += 1
            revenue += 20 * dur
        else:
            cars2.append((dep, dur))
    cars = cars2
    n = int(random.random() * 4)
    for i in range(n):
        d = random.randrange(1, 5)
        if len(cars) < 6:
            cars.append((hour + d, d)); admitted += 1
        else:
            rejected += 1
    hist.append(len(cars))
    print(f"Hour {hour}: {n} car{'s' if n != 1 else ''} arrived, {len(cars)} cars parked")
STILL = len(cars)
''' + PARKING_COMMON_TAIL

# ---- typical mistakes ----
PARKING_W_EXITED_ALL = PARKING_A.replace('print(f"Total exited cars: {exited}")', 'print(f"Total exited cars: {admitted}")')
PARKING_W_REVENUE_ALL = PARKING_A.replace(
    "    hist.append(len(cars))",
    "    hist.append(len(cars))\n    pass") .replace(
    'print(f"Total revenue: {revenue}")', 'print(f"Total revenue: {revenue + sum(d for _, d in cars) * 20}")')
PARKING_W_HARDCODED = '''
print("""Simulation duration: 8 hours
Parking capacity: 6
Hour 1: 1 car arrived, 1 cars parked
Hour 2: 3 cars arrived, 3 cars parked
Hour 3: 0 cars arrived, 3 cars parked
Hour 4: 3 cars arrived, 5 cars parked
Hour 5: 3 cars arrived, 6 cars parked
Hour 6: 2 cars arrived, 6 cars parked
Hour 7: 2 cars arrived, 5 cars parked
Hour 8: 3 cars arrived, 6 cars parked
Total admitted cars: 16
Total rejected cars: 1
Total exited cars: 10
Cars still parked: 6
Total revenue: 800
Average occupancy: 4.38
Maximum occupancy: 6
Maximum capacity utilization: 100.00%""")
'''
PARKING_W_AVG = PARKING_A.replace("{sum(hist)/8:.2f}", "{sum(hist)/7:.2f}")
PARKING_W_ARRIVALS_RANGE = PARKING_A.replace("random.randint(0, 3)", "random.randint(0, 2)")

# ---------------- darts ----------------
DARTS_A = '''
import random
def throw_dart():
    r = random.random()
    if r < 0.50:
        return 50
    elif r < 0.75:
        return 25
    elif r < 0.85:
        return 10
    return 0

def play_player(playernumber):
    a = throw_dart()
    b = throw_dart()
    c = throw_dart()
    total = a + b + c
    if total > 50:
        print(f"{playernumber}: {a} + {b} + {c} + 10 = {total + 10}")
        return total + 10
    print(f"{playernumber}: {a} + {b} + {c} = {total}")
    return total

def main():
    s1 = play_player(1)
    s2 = play_player(2)
    if s1 > s2:
        print("Winner: 1")
    elif s2 > s1:
        print("Winner: 2")
    else:
        print("Draw")
main()
'''
# B: randint(1,100) thresholds, player 2 plays FIRST (different order of random calls) but prints player 1 first
DARTS_B = '''
import random
def throw_dart():
    x = random.randint(1, 100)
    if x <= 50: return 50
    if x <= 75: return 25
    if x <= 85: return 10
    return 0

def play_player(playernumber):
    a, b, c = throw_dart(), throw_dart(), throw_dart()
    total = a + b + c
    line = f"{playernumber}: {a} + {b} + {c}"
    if total > 50:
        total += 10
        line += " + 10"
    return total, line + f" = {total}"

def main():
    t2, l2 = play_player(2)
    t1, l1 = play_player(1)
    print(l1)
    print(l2)
    print("Winner: 1" if t1 > t2 else "Winner: 2" if t2 > t1 else "Draw")
main()
'''
# C: random.choices with weights
DARTS_C = DARTS_A.replace('''    r = random.random()
    if r < 0.50:
        return 50
    elif r < 0.75:
        return 25
    elif r < 0.85:
        return 10
    return 0''', '''    return random.choices([50, 25, 10, 0], weights=[50, 25, 10, 15])[0]''')
DARTS_W_BONUS_GE = DARTS_A.replace("if total > 50:", "if total >= 50:")
DARTS_W_NO_BONUS_TERM = DARTS_A.replace('print(f"{playernumber}: {a} + {b} + {c} + 10 = {total + 10}")', 'print(f"{playernumber}: {a} + {b} + {c} = {total + 10}")')
DARTS_W_WINNER = DARTS_A.replace("if s1 > s2:", "if s1 < s2:")
DARTS_W_UNIFORM = DARTS_A.replace('''    r = random.random()
    if r < 0.50:
        return 50
    elif r < 0.75:
        return 25
    elif r < 0.85:
        return 10
    return 0''', '''    return random.choice([50, 25, 10])''')
DARTS_W_HARDCODED = '''
print("1: 25 + 50 + 10 + 10 = 95")
print("2: 10 + 25 + 10 = 45")
print("Winner: 1")
'''

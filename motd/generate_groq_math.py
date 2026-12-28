#!/usr/bin/env python3
import argparse
import json
import os
import random
import re
import sys
import urllib.error
import urllib.request
from datetime import date, datetime

# ================= CONFIGURATION =================
def load_env_var(var_names):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    env_candidates = [
        os.path.join(script_dir, ".env"),
        os.path.join(os.path.dirname(script_dir), ".env"),
        "/volume2/docker/trmnl/.env",
    ]
    for env_path in env_candidates:
        if os.path.isfile(env_path):
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    if key.strip() in var_names:
                        val = val.strip().strip('"').strip("'")
                        if val:
                            return val
    for env_var in var_names:
        key = os.environ.get(env_var, "").strip()
        if key:
            return key
    return ""


GEMINI_API_KEY = load_env_var(("GEMINI_API_KEY", "GOOGLE_API_KEY"))
GROQ_API_KEY = load_env_var(("GROQ_API_KEY", "API_KEY"))
KID_1_NAME = load_env_var(("KID_1_NAME",)) or "Alex"
KID_2_NAME = load_env_var(("KID_2_NAME",)) or "Sam"
DATA_DIR = load_env_var(("DATA_DIR",)) or "/volume2/docker/trmnl/data"

OUTPUT_FILE = os.path.join(DATA_DIR, "groq_math.json")
HISTORY_FILE = os.path.join(DATA_DIR, "groq_math_history.json")
HISTORY_MAX_MODES = 10
HISTORY_MAX_ITEMS = 40
NUM_MODES = 10

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
GEMINI_FALLBACK_MODELS = [
    "gemini-flash-lite-latest",
    "gemini-3.5-flash-lite",
    "gemini-flash-latest",
]
GEMINI_SKIP_KEYWORDS = (
    "embedding", "tts", "audio", "image", "vision", "veo",
    "imagen", "robotics", "computer-use", "deep-research", "live", "aqa"
)
GROQ_API_BASE = "https://api.groq.com/openai/v1"

# MCPS Grade 2 Pacing Schedule (School Year 2026-2027)
# Each entry: (start_date, end_date, unit_title, standards_desc, primary_modes)
PACING_CALENDAR = [
    ("2026-08-24", "2026-09-25", "UNIT 1: FLUENCY & DATA",
     "Sums and differences within 20, even/odd numbers, equal groups/arrays up to 5x5, and picture/bar graph comparisons.",
     [0, 2, 5, 6]),
    ("2026-09-26", "2026-10-23", "UNIT 2: PLACE VALUE TO 1,000",
     "Hundreds, tens, and ones; expanded form (e.g., 300 + 40 + 7); skip-counting by 5s, 10s, and 100s; comparing 3-digit numbers.",
     [4, 2, 3]),
    ("2026-10-24", "2026-11-25", "UNIT 3: ADD & SUBTRACT WITHIN 100",
     "Adding and subtracting 2-digit numbers within 100 with composing/decomposing tens, missing addends, and 1- or 2-step word problems.",
     [0, 1, 2, 3]),
    ("2026-11-26", "2026-12-23", "UNIT 4: MEASUREMENT & NUMBER LINES",
     "Measuring length in cm/m and in/ft, estimating lengths, and solving addition/subtraction length word problems within 100.",
     [7, 0, 2]),
    ("2027-01-04", "2027-02-12", "UNIT 5: ADD & SUBTRACT WITHIN 1,000",
     "Mental math +/- 10 or 100, adding and subtracting 3-digit numbers within 1,000 using place value strategies.",
     [3, 4, 1, 2]),
    ("2027-02-13", "2027-03-26", "UNIT 6: MONEY & TIME",
     "Counting combinations of quarters, dimes, nickels, and pennies; solving cent word problems; telling time to the nearest 5 minutes.",
     [8, 0, 1]),
    ("2027-03-27", "2027-05-07", "UNIT 7: GEOMETRY & FRACTIONS",
     "Identifying triangles, quadrilaterals, pentagons, hexagons, and cubes; partitioning into halves, thirds, and fourths.",
     [9, 5, 6]),
    ("2027-05-08", "2027-06-18", "UNIT 8: EQUAL GROUPS & MULTIPLICATION PREP",
     "Partitioning rectangles into rows and columns, repeated addition equations for arrays, and Grade 2 cumulative review.",
     [5, 6, 1, 3]),
]

SKIP_KEYWORDS = (
    "whisper", "guard", "tts", "audio", "embedding",
    "vision", "orpheus", "playai", "allam", "compound", "prompt-guard"
)

THEMED_ITEMS = [
    "NASA mission patches", "model rockets", "penguin pebbles", "eagle feathers",
    "Metro ride tokens", "mini pancakes", "volcano rocks", "music stickers",
    "marbles", "pokemon cards", "seashells", "acorns", "comic books",
    "fireflies", "building blocks", "grapes", "trail badges",
]


def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return {
                "modes": [m for m in data.get("modes", []) if isinstance(m, int)],
                "items": [i for i in data.get("items", []) if isinstance(i, str)],
            }
    except Exception:
        pass
    return {"modes": [], "items": []}


def save_history(history):
    try:
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
        trimmed = {
            "modes": history.get("modes", [])[-HISTORY_MAX_MODES:],
            "items": history.get("items", [])[-HISTORY_MAX_ITEMS:],
        }
        tmp = HISTORY_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(trimmed, f, indent=2)
        os.replace(tmp, HISTORY_FILE)
        os.chmod(HISTORY_FILE, 0o666)
    except Exception as e:
        print(f"History save error: {e}", file=sys.stderr)


def get_current_unit(today_str):
    for start_d, end_d, unit_title, standards_desc, primary_modes in PACING_CALENDAR:
        if start_d <= today_str <= end_d:
            return unit_title, standards_desc, primary_modes
    return (
        "GRADE 2 REVIEW",
        "2-digit and 3-digit addition/subtraction, place value, measurement, money/time, fractions, and equal groups.",
        list(range(NUM_MODES)),
    )


def _strip_emojis(s):
    cleaned = "".join(ch for ch in str(s) if ord(ch) < 0x1F000 and ord(ch) not in (0x200D, 0xFE0F))
    return re.sub(r"  +", " ", cleaned).strip()


def _normalize_math_symbols(s):
    text = str(s).replace("*", "×").replace("\n", " ")
    text = re.sub(r"\s/\s", " ÷ ", text)
    return _strip_emojis(text)


def _choose_fresh(pool, recent_items, prefix=""):
    fresh = [x for x in pool if f"{prefix}{x}" not in recent_items]
    return random.choice(fresh or pool)


def build_math_blueprint(use_val_and_kyle, primary_modes, forced_mode=None, history=None):
    history = history or {"modes": [], "items": []}
    recent_modes = set(history.get("modes", [])[-2:])
    recent_items = set(history.get("items", [])[-HISTORY_MAX_ITEMS:])

    if forced_mode is not None:
        mode = forced_mode
    else:
        # 70% active-unit primary modes, 30% spiral review across all modes
        if primary_modes and random.random() < 0.70:
            pool = [m for m in primary_modes if m not in recent_modes] or primary_modes
        else:
            pool = [m for m in range(NUM_MODES) if m not in recent_modes] or list(range(NUM_MODES))
        mode = random.choice(pool)

    if use_val_and_kyle:
        names = (KID_2_NAME, KID_1_NAME) if random.random() < 0.5 else (KID_1_NAME, KID_2_NAME)
    else:
        fallback_names = [n for n in ["Maya", "Leo", "Riley", "Chloe", "Noah", "Zoe"] if n not in (KID_1_NAME, KID_2_NAME)]
        names = tuple(random.sample(fallback_names, 2))

    n1, n2 = names
    items = _choose_fresh(THEMED_ITEMS, recent_items, prefix="item:")
    item_key = f"item:{items}"
    input_nums = set()

    if mode == 0:
        # Start-unknown or compare-unknown word problem (hide equation on front)
        if random.random() < 0.55:
            gave = random.randint(17, 38)
            left = random.randint(24, 56)
            ans = gave + left
            input_nums = {gave, left}
            expected_expr = ""
            expected_ans = f"? - {gave} = {left} → {ans} {items}"
            ans_core = str(ans)
            fallback_prompt = f"{n1} had some {items}, gave {gave} to {n2}, and has {left} left. How many did {n1} start with?"
            instruction = (
                f"Write a 1-sentence start-unknown word problem in 'prompt' where {n1} had some {items}, "
                f"gave {gave} to {n2}, and has {left} left, asking how many {n1} started with. "
                f"Set 'expression' to '' and 'answer' to '{expected_ans}'."
            )
        else:
            a = random.randint(46, 92)
            diff = random.randint(16, a - 18)
            ans = a - diff
            input_nums = {a, diff}
            expected_expr = ""
            expected_ans = f"{a} - {diff} = {ans} {items}"
            ans_core = str(ans)
            fallback_prompt = f"{n1} collected {a} {items}, which is {diff} more than {n2}. How many does {n2} have?"
            instruction = (
                f"Write a 1-sentence comparison word problem in 'prompt' where {n1} has {a} {items}, "
                f"which is {diff} more than {n2}, asking how many {n2} has. "
                f"Set 'expression' to '' and 'answer' to '{expected_ans}'."
            )

    elif mode == 1:
        # 2-step word problem (combine then take away)
        a = random.randint(26, 49)
        b = random.randint(17, 38)
        c = random.randint(14, 29)
        mid = a + b
        ans = mid - c
        input_nums = {a, b, c}
        expected_expr = ""
        expected_ans = f"{a} + {b} = {mid}; {mid} - {c} = {ans} {items}"
        ans_core = str(ans)
        fallback_prompt = f"{n1} has {a} {items}, {n2} adds {b} more, and they give away {c}. How many are left?"
        instruction = (
            f"Write a concise 2-step word problem in 'prompt' where {n1} has {a} {items}, "
            f"{n2} adds {b} more, and together they give away {c}, asking how many are left. "
            f"Set 'expression' to '' and 'answer' to '{expected_ans}'."
        )

    elif mode == 2:
        # Missing addend or missing subtrahend with regrouping
        if random.random() < 0.55:
            ones_a = random.randint(4, 9)
            ones_ans = random.randint(11 - ones_a, 9)
            a = random.randint(2, 5) * 10 + ones_a
            ans = random.randint(1, 3) * 10 + ones_ans
            total = a + ans
            input_nums = {a, total}
            expected_expr = f"{a} + ? = {total}"
            expected_ans = f"? = {ans}"
            ans_core = str(ans)
            fallback_prompt = (
                f"{n1} and {n2} need {total} in all. What missing number completes the equation?"
                if use_val_and_kyle else f"What missing number makes {total}?"
            )
            prompt_hint = (
                f"Write an encouraging 1-sentence prompt with {n1} and {n2} asking for the missing number that makes {total}."
                if use_val_and_kyle else f"Write a short guiding question asking what missing number makes {total}."
            )
            instruction = (
                f"Use this exact missing-addend puzzle: 'expression' MUST be '{expected_expr}' and 'answer' MUST be '{expected_ans}'. "
                f"{prompt_hint}"
            )
        else:
            ones_ans = random.randint(4, 9)
            ones_rem = random.randint(11 - ones_ans, 9)
            ans = random.randint(1, 3) * 10 + ones_ans
            rem = random.randint(2, 4) * 10 + ones_rem
            total = ans + rem
            input_nums = {total, rem}
            expected_expr = f"{total} - ? = {rem}"
            expected_ans = f"? = {ans}"
            ans_core = str(ans)
            fallback_prompt = (
                f"{n1} and {n2} started with {total} and have {rem} left. What number was subtracted?"
                if use_val_and_kyle else f"What number was subtracted from {total} to leave {rem}?"
            )
            prompt_hint = (
                f"Write a 1-sentence puzzle with {n1} and {n2} asking what number was subtracted from {total} to leave {rem}."
                if use_val_and_kyle else f"Ask what number was subtracted from {total} to leave {rem}."
            )
            instruction = (
                f"Use this exact missing-subtrahend puzzle: 'expression' MUST be '{expected_expr}' and 'answer' MUST be '{expected_ans}'. "
                f"{prompt_hint}"
            )

    elif mode == 3:
        # Borrowing across zero or 3-digit regrouping
        if random.random() < 0.5:
            a = random.choice([60, 70, 80, 90, 100, 200, 300])
            b = random.randint(14, min(68, a - 12))
            if b % 10 == 0:
                b += random.randint(3, 8)
            ans = a - b
            input_nums = {a, b}
            expected_expr = f"{a} - {b} = ?"
            expected_ans = str(ans)
            ans_core = str(ans)
            fallback_prompt = (
                f"{n1} and {n2} cheer you on: regroup across zero to solve!"
                if use_val_and_kyle else "Regroup across zero to find the difference!"
            )
            hint = f"Include {n1} and {n2} cheering the reader on to regroup across zero." if use_val_and_kyle else "Ask the reader to solve by regrouping across zero."
            instruction = f"Use this exact subtraction equation: 'expression' MUST be '{expected_expr}' and 'answer' MUST be '{expected_ans}'. {hint}"
        else:
            a = random.randint(145, 478)
            b = random.randint(126, 369)
            ans = a + b
            input_nums = {a, b}
            expected_expr = f"{a} + {b} = ?"
            expected_ans = str(ans)
            ans_core = str(ans)
            fallback_prompt = (
                f"{n1} and {n2} are tackling a 3-digit regrouping mission. Can you solve it?"
                if use_val_and_kyle else "Add the hundreds, tens, and ones with regrouping!"
            )
            hint = f"Include {n1} and {n2} tackling a 3-digit regrouping challenge." if use_val_and_kyle else "Ask the reader to solve this 3-digit addition challenge."
            instruction = f"Use this exact addition equation: 'expression' MUST be '{expected_expr}' and 'answer' MUST be '{expected_ans}'. {hint}"

    elif mode == 4:
        # Mental +/- 10 or 100 across a hundred boundary, or non-standard expanded form
        if random.random() < 0.5:
            h = random.randint(2, 7) * 100
            extra_t = random.randint(11, 18) * 10
            o = random.randint(1, 9)
            ans = h + extra_t + o
            input_nums = {h, extra_t, o}
            expected_expr = f"{h} + {extra_t} + {o}"
            expected_ans = str(ans)
            ans_core = str(ans)
            fallback_prompt = (
                f"{n1} and {n2} bundled extra tens! What 3-digit number does this equal?"
                if use_val_and_kyle else "Regroup the extra tens! What 3-digit number does this equal?"
            )
            instruction = (
                f"Use this exact place-value puzzle (with regrouped tens): 'expression' MUST be '{expected_expr}' and 'answer' MUST be '{expected_ans}'. "
                f"{'Include ' + n1 + ' and ' + n2 + ' in ' if use_val_and_kyle else 'In '}'prompt', ask what 3-digit number this equals."
            )
        else:
            boundary_cases = [
                (294, "+ 10", 304), (397, "+ 10", 407), (405, "- 10", 395),
                (503, "- 10", 493), (692, "+ 10", 702), (308, "- 10", 298),
                (389, "+ 100", 489), (512, "- 100", 412), (795, "+ 10", 805),
                (604, "- 10", 594),
            ]
            fresh_cases = [c for c in boundary_cases if f"bound:{c[0]}{c[1]}" not in recent_items]
            start_n, op_str, ans = random.choice(fresh_cases or boundary_cases)
            item_key = f"bound:{start_n}{op_str}"
            input_nums = {start_n, int(op_str.split()[1])}
            expected_expr = f"{start_n} {op_str} = ?"
            expected_ans = str(ans)
            ans_core = str(ans)
            fallback_prompt = (
                f"{n1} and {n2} challenge you to jump across the hundred in your head!"
                if use_val_and_kyle else "Solve mentally as you cross the hundred!"
            )
            instruction = (
                f"Use this exact mental-math boundary equation: 'expression' MUST be '{expected_expr}' and 'answer' MUST be '{expected_ans}'. "
                f"{'Include ' + n1 + ' and ' + n2 + ' in ' if use_val_and_kyle else 'In '}'prompt', ask the reader to solve it mentally across the hundred."
            )

    elif mode == 5:
        # Early equal-groups / array multiplication (student writes equation)
        rows = random.randint(3, 7)
        per_row = random.randint(4, 8)
        ans = rows * per_row
        input_nums = {rows, per_row}
        expected_expr = ""
        expected_ans = f"{rows} × {per_row} = {ans} {items}"
        ans_core = str(ans)
        fallback_prompt = f"{n1} and {n2} line up {rows} equal rows of {per_row} {items}. How many {items} in all?"
        instruction = (
            f"Write a 1-sentence array/equal-groups word problem in 'prompt' where {n1} and {n2} arrange "
            f"{rows} equal rows of {per_row} {items}, asking how many {items} in all. "
            f"Set 'expression' to '' and 'answer' to '{expected_ans}'."
        )

    elif mode == 6:
        # Concrete equal-sharing division (student writes equation)
        groups = random.randint(3, 6)
        each = random.randint(4, 9)
        total = groups * each
        input_nums = {total, groups}
        expected_expr = ""
        expected_ans = f"{total} ÷ {groups} = {each} {items}"
        ans_core = str(each)
        fallback_prompt = f"{n1} and {n2} share {total} {items} equally into {groups} bags. How many go in each bag?"
        instruction = (
            f"Write a 1-sentence equal-sharing word problem in 'prompt' where {n1} and {n2} share "
            f"{total} {items} equally into {groups} bags, asking how many go in each bag. "
            f"Set 'expression' to '' and 'answer' to '{expected_ans}'."
        )

    elif mode == 7:
        # Unit 4: Measurement & Number Line Jumps (cm / inches)
        unit_lbl = random.choice(["cm", "in"])
        if random.random() < 0.5:
            a = random.randint(27, 58)
            b = random.randint(15, 38)
            ans = a + b
            input_nums = {a, b}
            expected_expr = f"{a} {unit_lbl} + {b} {unit_lbl} = ?"
            expected_ans = f"{ans} {unit_lbl}"
            ans_core = str(ans)
            item_key = f"meas:add:{unit_lbl}"
            fallback_prompt = (
                f"{n1} and {n2} measured two pieces end-to-end. What is the total length?"
                if use_val_and_kyle else "Find the combined length on a number line!"
            )
            instruction = (
                f"Use this exact measurement equation: 'expression' MUST be '{expected_expr}' and 'answer' MUST be '{expected_ans}'. "
                f"Write a crisp 1-sentence measurement prompt ({'with ' + n1 + ' and ' + n2 if use_val_and_kyle else 'about a model rocket, penguin slide, or trail map'}) asking for the total length."
            )
        else:
            long_len = random.randint(54, 96)
            short_len = random.randint(18, long_len - 17)
            ans = long_len - short_len
            input_nums = {long_len, short_len}
            expected_expr = ""
            expected_ans = f"{long_len} - {short_len} = {ans} {unit_lbl}"
            ans_core = str(ans)
            item_key = f"meas:diff:{unit_lbl}"
            fallback_prompt = f"{n1}'s model rocket is {long_len} {unit_lbl} tall and {n2}'s is {short_len} {unit_lbl}. How much taller is {n1}'s?"
            instruction = (
                f"Write a 1-sentence length-comparison word problem in 'prompt' where {n1}'s object is {long_len} {unit_lbl} "
                f"and {n2}'s is {short_len} {unit_lbl}, asking how much longer {n1}'s is. "
                f"Set 'expression' to '' and 'answer' to '{expected_ans}'."
            )

    elif mode == 8:
        # Unit 6: Money (coins) & Elapsed Time (5-minute intervals)
        if random.random() < 0.5:
            q_cnt = random.randint(1, 3)
            d_cnt = random.randint(1, 4)
            n_cnt = random.randint(1, 3)
            p_cnt = random.choice([0, 2, 3, 4])
            total_c = q_cnt * 25 + d_cnt * 10 + n_cnt * 5 + p_cnt
            input_nums = {q_cnt, d_cnt, n_cnt, p_cnt}
            parts_expr = [f"{q_cnt}Q", f"{d_cnt}D", f"{n_cnt}N"]
            parts_words = [
                f"{q_cnt} {'quarter' if q_cnt == 1 else 'quarters'}",
                f"{d_cnt} {'dime' if d_cnt == 1 else 'dimes'}",
                f"{n_cnt} {'nickel' if n_cnt == 1 else 'nickels'}",
            ]
            if p_cnt:
                parts_expr.append(f"{p_cnt}P")
                parts_words.append(f"{p_cnt} pennies")
            expected_expr = " + ".join(parts_expr) + " = ?"
            expected_ans = f"{total_c}¢"
            ans_core = str(total_c)
            item_key = f"coins:{q_cnt}:{d_cnt}:{n_cnt}:{p_cnt}"
            coins_phrase = ", ".join(parts_words[:-1]) + " and " + parts_words[-1]
            fallback_prompt = (
                f"{n1} and {n2} count {coins_phrase}. How many cents in all?"
                if use_val_and_kyle else f"Count {coins_phrase}. How many cents in all?"
            )
            instruction = (
                f"Use this exact coin equation: 'expression' MUST be '{expected_expr}' and 'answer' MUST be '{expected_ans}'. "
                f"In 'prompt', name the coins ({coins_phrase}) and ask how many cents in all"
                f"{' with ' + n1 + ' and ' + n2 if use_val_and_kyle else ''}."
            )
        else:
            start_h = random.randint(1, 10)
            start_m = random.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50])
            add_m = random.choice([15, 20, 25, 30, 35, 40, 45])
            total_m = start_h * 60 + start_m + add_m
            end_h = (total_m // 60 - 1) % 12 + 1
            end_m = total_m % 60
            start_str = f"{start_h}:{start_m:02d}"
            end_str = f"{end_h}:{end_m:02d}"
            input_nums = {start_h, start_m, add_m}
            expected_expr = f"{start_str} + {add_m} min = ?"
            expected_ans = end_str
            ans_core = end_str
            item_key = f"time:{start_str}:{add_m}"
            fallback_prompt = (
                f"{n1} and {n2}'s Metro train leaves at {start_str} and rides for {add_m} minutes. What time does it arrive?"
                if use_val_and_kyle else f"A mission starts at {start_str} and lasts {add_m} minutes. What time does it finish?"
            )
            instruction = (
                f"Use this exact time equation: 'expression' MUST be '{expected_expr}' and 'answer' MUST be '{expected_ans}'. "
                f"Write a crisp 1-sentence elapsed-time prompt ({'with ' + n1 + ' and ' + n2 if use_val_and_kyle else 'about a NASA launch, Metro ride, or baking timer'}) starting at {start_str} for {add_m} minutes."
            )

    else:
        # Mode 9: Unit 7 Geometry (polygon sides) & Equal-Shares Fractions
        if random.random() < 0.5:
            shapes = [
                ("triangle", "triangles", 3),
                ("square", "squares", 4),
                ("pentagon", "pentagons", 5),
                ("hexagon", "hexagons", 6),
                ("octagon", "octagons", 8),
            ]
            s1, s2 = random.sample(shapes, 2)
            c1 = random.randint(2, 4)
            c2 = random.randint(1, 3)
            ans = c1 * s1[2] + c2 * s2[2]
            input_nums = {c1, c2}
            s1_lbl = s1[0] if c1 == 1 else s1[1]
            s2_lbl = s2[0] if c2 == 1 else s2[1]
            expected_expr = ""
            expected_ans = f"({c1} × {s1[2]}) + ({c2} × {s2[2]}) = {ans} sides"
            ans_core = str(ans)
            item_key = f"geo:{s1[0]}:{s2[0]}"
            fallback_prompt = f"{n1} and {n2} draw {c1} {s1_lbl} and {c2} {s2_lbl}. How many sides are there in all?"
            instruction = (
                f"Write a 1-sentence geometry word problem in 'prompt' where {n1} and {n2} draw "
                f"{c1} {s1_lbl} and {c2} {s2_lbl}, asking how many total sides they drew. "
                f"Set 'expression' to '' and 'answer' to '{expected_ans}'."
            )
        else:
            parts, part_word = random.choice([(2, "half"), (3, "third"), (4, "fourth")])
            each = random.randint(4, 12)
            total = parts * each
            input_nums = {parts, total}
            expected_expr = f"1/{parts} of {total} = ?"
            expected_ans = f"{total} ÷ {parts} = {each}"
            ans_core = str(each)
            item_key = f"frac:{parts}:{total}"
            fallback_prompt = (
                f"{n1} and {n2} split {total} {items} into {parts} equal shares. How many are in 1 {part_word}?"
                if use_val_and_kyle else f"Split {total} {items} into {parts} equal groups. How many are in 1 {part_word}?"
            )
            instruction = (
                f"Use this exact fraction puzzle: 'expression' MUST be '{expected_expr}' and 'answer' MUST be '{expected_ans}'. "
                f"In 'prompt', ask how many {items} are in 1 {part_word} when {total} {items} are split into {parts} equal shares"
                f"{' by ' + n1 + ' and ' + n2 if use_val_and_kyle else ''}."
            )

    return mode, expected_expr, expected_ans, ans_core, input_nums, instruction, fallback_prompt, item_key


def _prompt_leaks_answer(prompt, ans_core, input_nums):
    if not ans_core:
        return False
    if ans_core.isdigit() and int(ans_core) in input_nums:
        return False
    pattern = r"(?<!\d)" + re.escape(ans_core) + r"(?!\d)"
    return bool(re.search(pattern, prompt))


def get_available_gemini_models():
    req = urllib.request.Request(
        f"{GEMINI_API_BASE}/models?pageSize=100",
        headers={
            "x-goog-api-key": GEMINI_API_KEY,
            "User-Agent": "SynologyLaraPaperSidecar/1.0"
        },
        method="GET"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8")).get("models", [])

    models = []
    for m in data:
        if "generateContent" not in m.get("supportedGenerationMethods", []):
            continue
        raw_name = m.get("name", "")
        model_id = raw_name[7:] if raw_name.startswith("models/") else raw_name
        low = model_id.lower()
        if not low.startswith("gemini-") or any(k in low for k in GEMINI_SKIP_KEYWORDS):
            continue
        models.append(model_id)

    def sort_key(model_id):
        low = model_id.lower()
        if low == "gemini-flash-lite-latest":
            return (0, 0, 0.0, 0)
        if low == "gemini-flash-latest":
            return (0, 1, 0.0, 0)
        match = re.search(r"gemini-(\d+(?:\.\d+)?)", low)
        ver = float(match.group(1)) if match else 0.0
        is_preview = 1 if ("preview" in low or "exp" in low) else 0
        tier = (
            0 if "lite" in low else
            1 if "flash" in low else
            2 if "pro" in low else 3
        )
        return (1, is_preview, tier, -ver)

    models.sort(key=sort_key)
    return models[:4]


def get_available_groq_models():
    req = urllib.request.Request(
        f"{GROQ_API_BASE}/models",
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "User-Agent": "SynologyLaraPaperSidecar/1.0"
        },
        method="GET"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8")).get("data", [])

    models = [
        m["id"] for m in data
        if m.get("active", True) and not any(k in m["id"].lower() for k in SKIP_KEYWORDS)
    ]
    models.sort(key=lambda x: (
        0 if "70b" in x or "qwen" in x or "deepseek" in x or "120b" in x else
        1 if "20b" in x or "maverick" in x or "scout" in x else
        2 if "instant" in x or "8b" in x else 3
    ))
    return models


def call_gemini(model_id, system_prompt, user_prompt):
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.65,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "operation": {"type": "STRING"},
                    "expression": {"type": "STRING"},
                    "prompt": {"type": "STRING"},
                    "answer": {"type": "STRING"},
                },
                "required": ["operation", "expression", "prompt", "answer"],
            },
        },
    }
    req = urllib.request.Request(
        f"{GEMINI_API_BASE}/models/{model_id}:generateContent",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "x-goog-api-key": GEMINI_API_KEY,
            "Content-Type": "application/json",
            "User-Agent": "SynologyLaraPaperSidecar/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=12) as response:
        res_body = json.loads(response.read().decode("utf-8"))
        text = res_body["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)


def call_groq(model_id, system_prompt, user_prompt):
    payload = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.65
    }
    req = urllib.request.Request(
        f"{GROQ_API_BASE}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "SynologyLaraPaperSidecar/1.0"
        },
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as response:
        res_body = json.loads(response.read().decode("utf-8"))
        return json.loads(res_body["choices"][0]["message"]["content"])


def save_math_output(math_data, unit_title, expected_expr, expected_ans, ans_core, input_nums,
                     fallback_prompt, use_val_and_kyle, model_label,
                     dry_run=False, history=None, mode_idx=None, item_key=None):
    prompt_text = _normalize_math_symbols(math_data.get("prompt", ""))
    if not prompt_text or _prompt_leaks_answer(prompt_text, ans_core, input_nums):
        prompt_text = _normalize_math_symbols(fallback_prompt)

    # Always enforce deterministic operation, expression, and answer from the blueprint
    output = {
        "operation": _strip_emojis(unit_title),
        "expression": _normalize_math_symbols(expected_expr),
        "prompt": prompt_text,
        "answer": _normalize_math_symbols(expected_ans),
        "updated_at": datetime.now().strftime("%B %d, %I:%M %p"),
    }

    if dry_run:
        print(json.dumps(output, indent=2, ensure_ascii=False))
        return

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    temp_file = OUTPUT_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    os.replace(temp_file, OUTPUT_FILE)
    os.chmod(OUTPUT_FILE, 0o666)

    if history is not None:
        if mode_idx is not None:
            history.setdefault("modes", []).append(mode_idx)
        if item_key:
            history.setdefault("items", []).append(item_key)
        save_history(history)

    tag = f"{KID_1_NAME} & {KID_2_NAME}" if use_val_and_kyle else "General"
    print(f"[{datetime.now()}] Generated ({model_label} | {unit_title} | {tag}): {output['expression']} | {output['prompt']}")


def parse_args():
    parser = argparse.ArgumentParser(description="Generate daily Grade 2/3 Math JSON for TRMNL / LaraPaper.")
    parser.add_argument("--mode", type=int, choices=range(NUM_MODES), default=None,
                        help=f"Force a specific math mode (0..{NUM_MODES - 1}).")
    parser.add_argument("--date", type=str, default=None,
                        help="Override date (YYYY-MM-DD) for testing MCPS pacing units.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print JSON to stdout without writing output or history files.")
    parser.add_argument("--no-llm", action="store_true",
                        help="Use deterministic local blueprint without calling Gemini or Groq.")
    return parser.parse_args()


def main():
    args = parse_args()
    if not args.no_llm and not GEMINI_API_KEY and not GROQ_API_KEY:
        print("Error: GEMINI_API_KEY or GROQ_API_KEY not found in .env or environment.", file=sys.stderr)
        sys.exit(1)

    today_str = args.date or date.today().isoformat()
    unit_title, standards_desc, primary_modes = get_current_unit(today_str)
    history = load_history()

    # 70% probability of featuring the configured kids
    use_val_and_kyle = random.random() < 0.70

    (
        mode_idx,
        expected_expr,
        expected_ans,
        ans_core,
        input_nums,
        blueprint_instruction,
        fallback_prompt,
        item_key,
    ) = build_math_blueprint(
        use_val_and_kyle,
        primary_modes,
        forced_mode=args.mode,
        history=history,
    )

    if args.no_llm:
        save_math_output(
            {"prompt": fallback_prompt}, unit_title, expected_expr, expected_ans, ans_core, input_nums,
            fallback_prompt, use_val_and_kyle, "local/no-llm",
            dry_run=args.dry_run, history=history, mode_idx=mode_idx, item_key=item_key,
        )
        return

    if use_val_and_kyle:
        character_rule = f"CHARACTER REQUIREMENT: Feature BOTH '{KID_1_NAME}' and '{KID_2_NAME}' in 'prompt'!"
    else:
        character_rule = f"CHARACTER REQUIREMENT: Do NOT use the names {KID_1_NAME} or {KID_2_NAME}."

    system_prompt = (
        "You are an MCPS (Montgomery County Public Schools) Grade 2–3 math curriculum specialist using Amplify Desmos & Eureka standards, "
        "calibrated for an advanced Grade 2 student (late Grade 2 / early Grade 3 challenge level). "
        "Output ONLY valid JSON with these exact keys: "
        '{"operation": "STRING", "expression": "STRING", "prompt": "STRING", "answer": "STRING"}. '
        "Rules:\n"
        f"- 'operation': Use '{unit_title}'.\n"
        f"- {character_rule}\n"
        "- Follow the exact numbers, 'expression', and 'answer' given in the user blueprint.\n"
        "- 'prompt': Concise 1–2 sentence word problem or guiding question (max 110 characters). Do NOT leak the answer in 'prompt'. Never output color emojis."
    )

    user_prompt = f"Date: {today_str}. Unit: {unit_title} ({standards_desc}). Blueprint: {blueprint_instruction}"

    # 1. Primary: Gemini API (auto-discover active models for this key)
    if GEMINI_API_KEY:
        try:
            gemini_models = get_available_gemini_models() or GEMINI_FALLBACK_MODELS
        except Exception as e:
            print(f"Gemini model discovery error: {e}", file=sys.stderr)
            gemini_models = GEMINI_FALLBACK_MODELS

        for model_id in gemini_models:
            try:
                math_data = call_gemini(model_id, system_prompt, user_prompt)
                save_math_output(
                    math_data, unit_title, expected_expr, expected_ans, ans_core, input_nums,
                    fallback_prompt, use_val_and_kyle, f"gemini/{model_id}",
                    dry_run=args.dry_run, history=history, mode_idx=mode_idx, item_key=item_key,
                )
                return
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", errors="replace").strip().replace("\n", " ")[:200]
                print(f"Skipping gemini/{model_id}: {e} ({detail})", file=sys.stderr)
                continue
            except Exception as e:
                print(f"Skipping gemini/{model_id}: {e}", file=sys.stderr)
                continue

    # 2. Fallback: Groq API
    if GROQ_API_KEY:
        try:
            groq_models = get_available_groq_models()
        except Exception as e:
            print(f"Groq model discovery error: {e}", file=sys.stderr)
            groq_models = []

        for model_id in groq_models:
            try:
                math_data = call_groq(model_id, system_prompt, user_prompt)
                save_math_output(
                    math_data, unit_title, expected_expr, expected_ans, ans_core, input_nums,
                    fallback_prompt, use_val_and_kyle, f"groq/{model_id}",
                    dry_run=args.dry_run, history=history, mode_idx=mode_idx, item_key=item_key,
                )
                return
            except Exception as e:
                print(f"Skipping groq/{model_id}: {e}", file=sys.stderr)
                continue

    # 3. Last-resort deterministic fallback so the e-ink display stays fresh
    print("All LLM providers failed; using deterministic local fallback.", file=sys.stderr)
    save_math_output(
        {"prompt": fallback_prompt}, unit_title, expected_expr, expected_ans, ans_core, input_nums,
        fallback_prompt, use_val_and_kyle, "local/fallback",
        dry_run=args.dry_run, history=history, mode_idx=mode_idx, item_key=item_key,
    )


if __name__ == "__main__":
    main()

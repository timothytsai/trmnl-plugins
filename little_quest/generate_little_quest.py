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

OUTPUT_FILE = os.path.join(DATA_DIR, "little_quest.json")
HISTORY_FILE = os.path.join(DATA_DIR, "little_quest_history.json")
HISTORY_MAX = 60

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
SKIP_KEYWORDS = (
    "whisper", "guard", "tts", "audio", "embedding",
    "vision", "orpheus", "playai", "allam", "compound", "prompt-guard"
)

# MCPS 2026-2027 Non-School Days (kid-friendly badges)
MCPS_HOLIDAYS = {
    "2026-09-07": "Labor Day • Play Day!",
    "2026-09-21": "No School • Bonus Quest!",
    "2026-10-16": "No School • Bonus Quest!",
    "2026-11-02": "No School • Bonus Quest!",
    "2026-11-03": "Election Day • Play Day!",
    "2026-11-26": "Happy Thanksgiving!",
    "2026-11-27": "Thanksgiving Break!",
    "2026-12-24": "Winter Break Fun!",
    "2026-12-25": "Winter Break Fun!",
    "2026-12-28": "Winter Break Fun!",
    "2026-12-29": "Winter Break Fun!",
    "2026-12-30": "Winter Break Fun!",
    "2026-12-31": "Winter Break Fun!",
    "2027-01-01": "Happy New Year!",
    "2027-01-18": "MLK Jr. Day • Play Day!",
    "2027-01-25": "No School • Bonus Quest!",
    "2027-02-15": "Presidents' Day • Play Day!",
    "2027-03-09": "No School • Bonus Quest!",
    "2027-03-26": "Spring Break Fun!",
    "2027-03-29": "Spring Break Fun!",
    "2027-03-30": "Spring Break Fun!",
    "2027-03-31": "Spring Break Fun!",
    "2027-04-01": "Spring Break Fun!",
    "2027-04-02": "Spring Break Fun!",
    "2027-04-12": "No School • Bonus Quest!",
    "2027-04-22": "No School • Bonus Quest!",
    "2027-05-17": "No School • Bonus Quest!",
    "2027-05-31": "Memorial Day • Play Day!",
}


def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [x for x in data if isinstance(x, str)]
    except Exception:
        return []


def save_history(history):
    try:
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
        tmp = HISTORY_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(history[-HISTORY_MAX:], f)
        os.replace(tmp, HISTORY_FILE)
        os.chmod(HISTORY_FILE, 0o666)
    except Exception as e:
        print(f"History save error: {e}", file=sys.stderr)


def get_day_badge(today_obj):
    today_str = today_obj.isoformat()
    if today_str in MCPS_HOLIDAYS:
        return MCPS_HOLIDAYS[today_str], "HOLIDAY BRAIN SPARK"
    if today_obj.weekday() >= 5:
        return "Weekend Explorer Mode!", "WEEKEND BRAIN SPARK"
    return f"Happy {today_obj.strftime('%A')}!", "DAILY BRAIN SPARK"


def _make_three_int_options(ans, min_val=1, max_val=12):
    options = [ans]
    candidates = [ans - 1, ans + 1, ans - 2, ans + 2, ans + 3, ans - 3]
    random.shuffle(candidates)
    for c in candidates:
        if min_val <= c <= max_val and c not in options:
            options.append(c)
        if len(options) == 3:
            break
    step = 1
    while len(options) < 3:
        for c in (ans + step, ans - step):
            if c >= min_val and c not in options:
                options.append(c)
                if len(options) == 3:
                    break
        step += 1
    random.shuffle(options)
    return [str(x) for x in options]


def _pick_unseen(pool, key_fn, recent_keys):
    fresh = [item for item in pool if key_fn(item) not in recent_keys]
    return random.choice(fresh if fresh else pool)


def build_little_quest_blueprint(forced_mode=None, recent_keys=None):
    recent_keys = set(recent_keys or [])
    mode_idx = forced_mode if forced_mode is not None else random.randint(0, 5)

    # ------------------------------------------------------------
    # MODE 0: I SPY & COUNT (Solo 4yo + 2nd Grader Bonus Math)
    # ------------------------------------------------------------
    if mode_idx == 0:
        # High-contrast 1-bit shapes & distinct silhouettes for crisp e-ink rendering
        icon_sets = [
            ("★", "stars", "▲", "triangles", "●", "circles"),
            ("■", "squares", "○", "hollow circles", "◆", "diamonds"),
            (":heart:", "hearts", "★", "stars", "▲", "triangles"),
            ("★", "stars", ":car:", "cars", ":fish:", "fish"),
            ("▲", "triangles", ":rocket:", "rockets", ":umbrella:", "umbrellas"),
            ("●", "dots", ":frog:", "frogs", "★", "stars"),
        ]
        t_icon, t_name, o1_icon, o1_name, o2_icon, o2_name = random.choice(icon_sets)
        target_count = random.randint(4, 8)
        remaining = 15 - target_count
        o1_count = random.randint(3, min(7, remaining - 2))
        o2_count = remaining - o1_count

        cells = [t_icon] * target_count + [o1_icon] * o1_count + [o2_icon] * o2_count
        random.shuffle(cells)
        grid_rows = ["   ".join(cells[i:i + 5]) for i in range(0, 15, 5)]

        options = _make_three_int_options(target_count, min_val=2, max_val=10)
        correct_letter = "ABC"[options.index(str(target_count))]

        if target_count > o1_count:
            bonus_q = f"Big Sibling Bonus: How many more {t_name} than {o1_name}?"
            bonus_a = f"{target_count - o1_count} more"
        else:
            bonus_q = f"Big Sibling Bonus: How many {t_name} and {o1_name} altogether?"
            bonus_a = f"{target_count + o1_count} total"

        return {
            "mode_id": "i_spy",
            "history_key": f"i_spy:{t_name}:{target_count}",
            "game_mode": ":search: I Spy & Count",
            "category_tag": "SOLO COUNT",
            "play_badge": "4YO SOLO • 2ND GRADER BONUS",
            "visual_type": "grid",
            "visual_lines": grid_rows,
            "choices": options,
            "correct_letter": correct_letter,
            "answer": f"{correct_letter}) {target_count} {t_icon}",
            "default_prompt": f"Point and count! How many {t_icon} {t_name} are hiding in the box?",
            "default_host_tip": bonus_q,
            "default_explanation": f"There are {target_count} {t_name}! ({bonus_a})",
            "llm_instruction": (
                f"Write a cheerful 1-sentence counting prompt asking how many {t_icon} {t_name} are in the picture. "
                f"Keep the exact Big Sibling Bonus in 'host_tip': '{bonus_q}'. "
                f"In 'explanation', confirm there are {target_count} {t_name} and include '({bonus_a})'."
            ),
        }

    # ------------------------------------------------------------
    # MODE 1: PATTERN TRAIN (Solo 4yo visual pattern)
    # ------------------------------------------------------------
    if mode_idx == 1:
        pattern_pool = [
            ("AB", "●", "▲", None, "★", "●   ▲   ●   ▲   ●   [ ? ]", "▲", ["▲", "●", "★"], "circle, triangle repeats"),
            ("AB", "■", "○", None, "▲", "■   ○   ■   ○   ■   [ ? ]", "○", ["○", "■", "▲"], "square, circle repeats"),
            ("AB", "★", "☆", None, "●", "★   ☆   ★   ☆   ★   [ ? ]", "☆", ["☆", "★", "●"], "dark star, white star repeats"),
            ("AAB", ":frog:", ":star:", None, ":apple:", ":frog:   :frog:   :star:   :frog:   :frog:   [ ? ]", ":star:", [":star:", ":frog:", ":apple:"], "frog, frog, star repeats"),
            ("AAB", "▲", "●", None, "■", "▲   ▲   ●   ▲   ▲   [ ? ]", "●", ["●", "▲", "■"], "two triangles, then one circle"),
            ("ABC", ":apple:", ":banana:", ":grape:", None, ":apple:   :banana:   :grape:   :apple:   :banana:   [ ? ]", ":grape:", [":grape:", ":apple:", ":banana:"], "apple, banana, grape repeats"),
            ("ABC", ":car:", ":bus:", ":rocket:", None, ":car:   :bus:   :rocket:   :car:   :bus:   [ ? ]", ":rocket:", [":rocket:", ":car:", ":bus:"], "car, bus, rocket repeats"),
            ("ABB", ":dog:", ":cat:", None, ":fish:", ":dog:   :cat:   :cat:   :dog:   :cat:   [ ? ]", ":cat:", [":cat:", ":dog:", ":fish:"], "one dog, then two cats"),
            ("AB", "▲", "△", None, "○", "▲   △   ▲   △   ▲   [ ? ]", "△", ["△", "▲", "○"], "black triangle, white triangle"),
        ]
        pat = _pick_unseen(pattern_pool, lambda p: f"pat:{p[5]}", recent_keys)
        _, _, _, _, _, seq_str, ans_sym, raw_opts, rule_text = pat
        options = raw_opts[:]
        random.shuffle(options)
        correct_letter = "ABC"[options.index(ans_sym)]

        return {
            "mode_id": "pattern_train",
            "history_key": f"pat:{seq_str}",
            "game_mode": ":train: Pattern Train",
            "category_tag": "SOLO PATTERN",
            "play_badge": "4YO SOLO OR CO-OP",
            "visual_type": "big_line",
            "visual_lines": [seq_str],
            "choices": options,
            "correct_letter": correct_letter,
            "answer": f"{correct_letter}) {ans_sym}",
            "default_prompt": "Choo-choo! What comes next on the Pattern Train?",
            "default_host_tip": "Co-Op Tip: Say the pattern out loud like a song together!",
            "default_explanation": f"{ans_sym} is next because {rule_text}!",
            "llm_instruction": (
                f"Write a short, playful 1-sentence train/pattern prompt asking what comes next (max 75 chars). "
                f"Do NOT repeat the symbols in 'prompt' since they are already shown huge above. "
                f"In 'host_tip', give the 2nd grader a 1-sentence fun way to help (e.g. chant or clap the pattern). "
                f"In 'explanation', explain briefly that {ans_sym} comes next ({rule_text})."
            ),
        }

    # ------------------------------------------------------------
    # MODE 2: VISUAL ODD ONE OUT (Solo 4yo + reasoning)
    # ------------------------------------------------------------
    if mode_idx == 2:
        odd_pool = [
            (":apple: Apple", ":banana: Banana", ":car: Car", ":car: Car", "You can't eat a car—the others are fruit!"),
            (":dog: Dog", ":cat: Cat", ":rocket: Rocket", ":rocket: Rocket", "A rocket flies to space—the others are pets!"),
            (":fish: Fish", ":whale: Whale", ":bird: Bird", ":bird: Bird", "A bird flies in the sky—the others swim!"),
            (":shirt: Shirt", ":shoe: Shoe", ":pizza: Pizza", ":pizza: Pizza", "You eat pizza—you wear the other two!"),
            (":car: Car", ":bus: Bus", ":tree: Tree", ":tree: Tree", "A tree grows in dirt—the others have wheels!"),
            (":sun: Sun", ":moon: Moon", ":house: House", ":house: House", "A house is on the ground—the others are in the sky!"),
            (":frog: Frog", ":turtle: Turtle", ":train: Train", ":train: Train", "A train is a machine—the others are animals!"),
            (":spoon: Spoon", ":fork: Fork", ":balloon: Balloon", ":balloon: Balloon", "A balloon floats—the others help you eat!"),
            ("← Left", "← Left", "→ Right", "→ Right", "One arrow points the opposite way!"),
            ("● Circle", "● Circle", "▲ Triangle", "▲ Triangle", "Triangle has 3 pointy corners—circles are round!"),
        ]
        item1, item2, item3, odd_item, reason = _pick_unseen(odd_pool, lambda x: f"odd:{x[3]}", recent_keys)
        options = [item1, item2, item3]
        random.shuffle(options)
        correct_letter = "ABC"[options.index(odd_item)]

        return {
            "mode_id": "odd_one_out",
            "history_key": f"odd:{odd_item}",
            "game_mode": ":eye: Odd One Out",
            "category_tag": "SOLO SPOTTER",
            "play_badge": "4YO SOLO OR CO-OP",
            "visual_type": "big_line",
            "visual_lines": [f"{options[0].split()[0]}     {options[1].split()[0]}     {options[2].split()[0]}"],
            "choices": options,
            "correct_letter": correct_letter,
            "answer": f"{correct_letter}) {odd_item}",
            "default_prompt": "Two of these belong together! Which one does NOT belong?",
            "default_host_tip": "Co-Op Tip: After they point, ask 'Why doesn't that one belong?'",
            "default_explanation": reason,
            "forbidden_in_prompt": [odd_item.split(" ", 1)[1]] if " " in odd_item else [odd_item],
            "llm_instruction": (
                f"Write a short, playful 1-sentence odd-one-out question asking which of the 3 pictures does NOT belong (max 75 chars). "
                f"Do NOT name the answer ({odd_item}). "
                f"In 'host_tip', prompt the 2nd grader to ask 'Why?' after the 4-year-old picks. "
                f"In 'explanation', briefly state: '{reason}'."
            ),
        }

    # ------------------------------------------------------------
    # MODE 3: PICTURE MATH & TEN-FRAME (Solo counting + Host)
    # ------------------------------------------------------------
    if mode_idx == 3:
        math_kind = random.choice(["add", "sub", "ten_frame"])
        if math_kind == "add":
            icon, name = random.choice([
                (":apple:", "apples"), (":star:", "stars"), (":frog:", "frogs"),
                (":cookie:", "cookies"), (":car:", "cars"), (":balloon:", "balloons")
            ])
            a = random.randint(2, 5)
            b = random.randint(1, min(5, 10 - a))
            ans = a + b
            visual_type = "big_line"
            left_grp = " ".join([icon] * a)
            right_grp = " ".join([icon] * b)
            visual_lines = [f"{left_grp}   +   {right_grp}   =   ?"]
            default_prompt = f"Count them all together! How many {name} are there?"
            default_tip = f"Co-Op Tip: Count the first {a}, then keep counting on!"
            default_expl = f"{a} + {b} = {ans} {name}!"
            hkey = f"math_add:{name}:{a}+{b}"
        elif math_kind == "sub":
            icon, name = random.choice([
                ("★", "stars"), ("●", "dots"), ("▲", "triangles"),
                (":apple:", "apples"), (":frog:", "frogs"), (":fish:", "fish")
            ])
            start = random.randint(4, 8)
            take = random.randint(1, min(3, start - 2))
            ans = start - take
            visual_type = "big_line"
            left_grp = " ".join([icon] * start)
            right_grp = " ".join([icon] * take)
            visual_lines = [f"{left_grp}  -  {right_grp}  =  ?"]
            default_prompt = f"Start with {start} {name} and take away {take}. How many are left?"
            default_tip = f"Co-Op Tip: Cover {take} {name} with your fingers and count what's left!"
            default_expl = f"{start} - {take} = {ans} {name} left!"
            hkey = f"math_sub:{name}:{start}-{take}"
        else:
            ans = random.randint(4, 10)
            row1 = ["●" if i < ans else "○" for i in range(5)]
            row2 = ["●" if i + 5 < ans else "○" for i in range(5)]
            visual_type = "grid"
            visual_lines = ["   ".join(row1), "   ".join(row2)]
            default_prompt = "Ten-Frame Count! How many black dots do you see?"
            if ans >= 6:
                default_tip = "Big Sibling Tip: The top row is a full 5—count on from 5!"
            elif ans == 5:
                default_tip = "Big Sibling Tip: Notice how one full row always equals 5!"
            else:
                default_tip = "Big Sibling Tip: The top row holds 5—count the dots or empty spots!"
            default_expl = f"There are {ans} black dots in the ten-frame!"
            hkey = f"math_tf:{ans}"

        options = _make_three_int_options(ans, min_val=1, max_val=10)
        correct_letter = "ABC"[options.index(str(ans))]

        return {
            "mode_id": "picture_math",
            "history_key": hkey,
            "game_mode": ":apple: Picture Math",
            "category_tag": "COUNT + HOST",
            "play_badge": "4YO SOLO OR CO-OP",
            "visual_type": visual_type,
            "visual_lines": visual_lines,
            "choices": options,
            "correct_letter": correct_letter,
            "answer": f"{correct_letter}) {ans}",
            "default_prompt": default_prompt,
            "default_host_tip": default_tip,
            "default_explanation": default_expl,
            "llm_instruction": (
                f"Rewrite this Pre-K math question cheerfully (max 75 chars) without leaking the answer ({ans}): '{default_prompt}'. "
                f"Keep a helpful 1-sentence tip for the 2nd grader in 'host_tip' (similar to '{default_tip}'). "
                f"In 'explanation', confirm: '{default_expl}'."
            ),
        }

    # ------------------------------------------------------------
    # MODE 4: SOUND & RHYME SHOW (2nd Grader Host Co-Op)
    # ------------------------------------------------------------
    if mode_idx == 4:
        sub_kind = random.choice(["cvc", "start_sound", "rhyme"])
        if sub_kind == "cvc":
            cvc_pool = [
                (":cat:", "C  _  T", "A", ["A", "O", "U"], "CAT", "/a/ as in apple"),
                (":dog:", "D  _  G", "O", ["O", "A", "I"], "DOG", "/o/ as in octopus"),
                (":sun:", "S  _  N", "U", ["U", "A", "E"], "SUN", "/u/ as in umbrella"),
                (":pig:", "P  _  G", "I", ["I", "O", "U"], "PIG", "/i/ as in igloo"),
                (":bus:", "B  _  S", "U", ["U", "A", "I"], "BUS", "/u/ as in up"),
                (":hat:", "H  _  T", "A", ["A", "E", "O"], "HAT", "/a/ as in ant"),
                (":fox:", "F  _  X", "O", ["O", "U", "A"], "FOX", "/o/ as in otter"),
                (":hen:", "H  _  N", "E", ["E", "A", "O"], "HEN", "/e/ as in egg"),
            ]
            emoji, blank_word, ans, raw_opts, full_word, sound_hint = _pick_unseen(
                cvc_pool, lambda x: f"cvc:{x[4]}", recent_keys
            )
            options = raw_opts[:]
            random.shuffle(options)
            correct_letter = "ABC"[options.index(ans)]
            visual_lines = [f"{emoji}     {blank_word}"]
            default_prompt = "Look at the picture! Which missing letter fills in the blank?"
            default_tip = "Host Script: Say the picture's name slowly! Which letter makes the middle sound?"
            default_expl = f"{ans} makes {full_word} ({sound_hint})!"
            hkey = f"cvc:{full_word}"
            forbidden_in_prompt = [full_word]
            llm_instruction = (
                f"Write a cheerful 1-sentence phonics question (max 75 chars) asking which missing letter fills in the blank for the picture shown above. "
                f"NEVER spell or write the word '{full_word}' (or '{ans}') anywhere in 'prompt' or 'host_tip' — refer to it only as 'the picture' or 'this word' so you do NOT give away the answer! "
                f"Keep a clear 1-sentence coaching tip for the 2nd grader in 'host_tip' (like '{default_tip}') without writing '{full_word}'. "
                f"In 'explanation', confirm: '{default_expl}'."
            )
        elif sub_kind == "start_sound":
            sound_pool = [
                ("B", "/b/", ":banana: Banana", [":dog: Dog", ":car: Car"]),
                ("M", "/m/", ":moon: Moon", [":apple: Apple", ":turtle: Turtle"]),
                ("S", "/s/", ":sun: Sun", [":bear: Bear", ":balloon: Balloon"]),
                ("F", "/f/", ":frog: Frog", [":cat: Cat", ":bus: Bus"]),
                ("T", "/t/", ":turtle: Turtle", [":pizza: Pizza", ":duck: Duck"]),
                ("P", "/p/", ":pizza: Pizza", [":dog: Dog", ":fish: Fish"]),
                ("D", "/d/", ":duck: Duck", [":apple: Apple", ":car: Car"]),
                ("R", "/r/", ":rocket: Rocket", [":banana: Banana", ":frog: Frog"]),
            ]
            letter, sound, ans, dists = _pick_unseen(sound_pool, lambda x: f"snd:{x[0]}", recent_keys)
            options = [ans] + dists
            random.shuffle(options)
            correct_letter = "ABC"[options.index(ans)]
            visual_lines = [f"Letter   {letter}   ({sound})"]
            default_prompt = f"Which picture starts with the {sound} sound like {letter}?"
            default_tip = f"Host Script: Say each picture name out loud and listen to the first sound!"
            default_expl = f"{ans} starts with {letter} ({sound})!"
            hkey = f"snd:{letter}"
            forbidden_in_prompt = [ans.split(" ", 1)[1]] if " " in ans else [ans]
            llm_instruction = (
                f"Write a cheerful 1-sentence phonics question (max 75 chars) matching: '{default_prompt}'. "
                f"Keep a clear 1-sentence coaching tip for the 2nd grader in 'host_tip' (like '{default_tip}'). "
                f"Do NOT leak the answer ({ans}) in 'prompt' or 'host_tip'. "
                f"In 'explanation', confirm: '{default_expl}'."
            )
        else:
            rhyme_pool = [
                (":frog: FROG", ":dog: Dog", [":sun: Sun", ":bus: Bus"]),
                (":cat: CAT", ":hat: Hat", [":fish: Fish", ":car: Car"]),
                (":bee: BEE", ":tree: Tree", [":dog: Dog", ":apple: Apple"]),
                (":star: STAR", ":car: Car", [":frog: Frog", ":balloon: Balloon"]),
                (":mouse: MOUSE", ":house: House", [":banana: Banana", ":duck: Duck"]),
                (":cake: CAKE", ":snake: Snake", [":moon: Moon", ":train: Train"]),
                (":duck: DUCK", ":truck: Truck", [":flower: Flower", ":pizza: Pizza"]),
                (":goat: GOAT", ":boat: Boat", [":apple: Apple", ":bear: Bear"]),
            ]
            target, ans, dists = _pick_unseen(rhyme_pool, lambda x: f"rhy:{x[0]}", recent_keys)
            options = [ans] + dists
            random.shuffle(options)
            correct_letter = "ABC"[options.index(ans)]
            visual_lines = [f"{target}   ↔   ?"]
            default_prompt = f"Rhyme Time! Which picture rhymes with {target.split()[1]}?"
            default_tip = f"Host Script: Say '{target.split()[1]}' with each choice—which two sound alike?"
            default_expl = f"{target.split()[1]} and {ans.split()[1]} rhyme!"
            hkey = f"rhy:{target}"
            forbidden_in_prompt = [ans.split(" ", 1)[1]] if " " in ans else [ans]
            llm_instruction = (
                f"Write a cheerful 1-sentence rhyme question (max 75 chars) matching: '{default_prompt}'. "
                f"Keep a clear 1-sentence coaching tip for the 2nd grader in 'host_tip' (like '{default_tip}'). "
                f"Do NOT leak the answer ({ans}) in 'prompt' or 'host_tip'. "
                f"In 'explanation', confirm: '{default_expl}'."
            )

        return {
            "mode_id": "phonics_rhyme",
            "history_key": hkey,
            "game_mode": ":music: Sound & Rhyme",
            "category_tag": "CO-OP SOUNDS",
            "play_badge": "ASK BIG SIBLING TO HOST!",
            "visual_type": "big_line",
            "visual_lines": visual_lines,
            "choices": options,
            "correct_letter": correct_letter,
            "answer": f"{correct_letter}) {ans}",
            "default_prompt": default_prompt,
            "default_host_tip": default_tip,
            "default_explanation": default_expl,
            "forbidden_in_prompt": forbidden_in_prompt,
            "llm_instruction": llm_instruction,
        }

    # ------------------------------------------------------------
    # MODE 5: GUESS WHO I AM! (3-Clue Host Co-Op Mystery)
    # ------------------------------------------------------------
    mystery_pool = [
        (":fire_truck: Fire Truck", [":tractor: Tractor", ":bus: School Bus"], [
            "1. I am bright red with big wheels.",
            "2. I have a loud siren and flashing lights.",
            "3. I carry a tall ladder and spray water!",
        ], "Fire trucks rush to put out fires!"),
        (":giraffe: Giraffe", [":elephant: Elephant", ":lion: Lion"], [
            "1. I live in sunny Africa.",
            "2. I have brown spots all over my coat.",
            "3. My super-long neck reaches the top leaves!",
        ], "Giraffes are the tallest land animals!"),
        (":penguin: Penguin", [":duck: Duck", ":owl: Owl"], [
            "1. I wear a black-and-white feather tuxedo.",
            "2. I waddle on the ice and cannot fly.",
            "3. I zoom fast underwater to catch fish!",
        ], "Penguins are awesome swimmers!"),
        (":bee: Honeybee", [":butterfly: Butterfly", ":ladybug: Ladybug"], [
            "1. I wear yellow and black stripes.",
            "2. I buzz from flower to flower.",
            "3. I help make sweet, sticky honey!",
        ], "Honeybees make honey in their hive!"),
        (":octopus: Octopus", [":whale: Whale", ":crab: Crab"], [
            "1. I live deep under the ocean.",
            "2. I can squeeze into tiny rocky caves.",
            "3. I have EIGHT wiggly arms!",
        ], "An octopus has 8 arms!"),
        (":train: Train", [":plane: Airplane", ":boat: Sailboat"], [
            "1. I roll on long metal tracks.",
            "2. I pull lots of cars behind me.",
            "3. My whistle goes CHOO-CHOO!",
        ], "Trains travel along railroad tracks!"),
        (":frog: Frog", [":turtle: Turtle", ":bunny: Bunny"], [
            "1. I love sitting on green lily pads.",
            "2. I use my sticky tongue to catch bugs.",
            "3. I hop far and say RIBBIT!",
        ], "Frogs hop and say ribbit!"),
        (":rocket: Rocket", [":car: Car", ":helicopter: Helicopter"], [
            "1. I roar loudly when I blast off!",
            "2. Astronauts ride safely inside me.",
            "3. I zoom all the way to outer space!",
        ], "Rockets blast off into space!"),
        (":elephant: Elephant", [":bear: Bear", ":zebra: Zebra"], [
            "1. I am the biggest animal on land.",
            "2. I have huge floppy ears to stay cool.",
            "3. I spray water with my long trunk!",
        ], "Elephants use their long trunk like a hand!"),
        (":owl: Owl", [":bird: Robin", ":hen: Chicken"], [
            "1. I have giant round eyes to see in the dark.",
            "2. I wake up at night while you sleep.",
            "3. I sit in a tree and say HOO-HOO!",
        ], "Owls are awake at night and say hoo-hoo!"),
    ]
    ans, dists, clues, fact = _pick_unseen(mystery_pool, lambda x: f"who:{x[0]}", recent_keys)
    options = [ans] + dists
    random.shuffle(options)
    correct_letter = "ABC"[options.index(ans)]

    return {
        "mode_id": "who_am_i",
        "history_key": f"who:{ans}",
        "game_mode": ":paw: Guess Who I Am!",
        "category_tag": "CO-OP MYSTERY",
        "play_badge": "ASK BIG SIBLING TO READ!",
        "visual_type": "clues",
        "visual_lines": clues,
        "choices": options,
        "correct_letter": correct_letter,
        "answer": f"{correct_letter}) {ans}",
        "default_prompt": "Listen to the 3 clues and point to who is hiding!",
        "default_host_tip": "Host Script: Read Clue 1 first—see if they can guess before Clue 3!",
        "default_explanation": fact,
        "forbidden_in_prompt": [ans.split(" ", 1)[1]] if " " in ans else [ans],
        "llm_instruction": (
            f"Write an excited 1-sentence intro prompt (max 70 chars) inviting the 4-year-old to listen to the clues and point to the right picture. "
            f"Do NOT name '{ans}' in 'prompt' or 'host_tip'. "
            f"Keep 'host_tip' as a fun 1-sentence instruction for the 2nd grader reading the clues aloud. "
            f"In 'explanation', include this fun fact: '{fact}'."
        ),
    }


def get_available_gemini_models():
    req = urllib.request.Request(
        f"{GEMINI_API_BASE}/models?pageSize=100",
        headers={
            "x-goog-api-key": GEMINI_API_KEY,
            "User-Agent": "SynologyLaraPaperSidecar/1.0",
        },
        method="GET",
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
        tier = 0 if "lite" in low else 1 if "flash" in low else 2 if "pro" in low else 3
        return (1, is_preview, tier, -ver)

    models.sort(key=sort_key)
    return models[:4]


def get_available_groq_models():
    req = urllib.request.Request(
        f"{GROQ_API_BASE}/models",
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "User-Agent": "SynologyLaraPaperSidecar/1.0",
        },
        method="GET",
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
            "temperature": 0.75,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "prompt": {"type": "STRING"},
                    "host_tip": {"type": "STRING"},
                    "explanation": {"type": "STRING"},
                },
                "required": ["prompt", "host_tip", "explanation"],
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
            {"role": "user", "content": user_prompt},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.75,
    }
    req = urllib.request.Request(
        f"{GROQ_API_BASE}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "SynologyLaraPaperSidecar/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as response:
        res_body = json.loads(response.read().decode("utf-8"))
        return json.loads(res_body["choices"][0]["message"]["content"])


def _contains_leaked_answer(text, forbidden_terms):
    if not text or not forbidden_terms:
        return False
    for term in forbidden_terms:
        term = str(term).strip()
        if not term:
            continue
        if re.search(rf"\b{re.escape(term)}\b", text, re.IGNORECASE):
            return True
        # Also catch spaced-out spellings like "C A T" or "C-A-T" for single words
        if term.isalpha() and len(term) >= 3:
            spaced_pattern = r"\b" + r"[\s\-]+".join(re.escape(ch) for ch in term) + r"\b"
            if re.search(spaced_pattern, text, re.IGNORECASE):
                return True
    return False


def build_final_payload(blueprint, llm_copy, day_badge, quest_banner):
    def _strip_emojis(s):
        cleaned = "".join(ch for ch in s if ord(ch) < 0x1F000 and ord(ch) not in (0x200D, 0xFE0F))
        return re.sub(r"  +", " ", cleaned).strip()

    prompt = _strip_emojis(str(llm_copy.get("prompt") or blueprint["default_prompt"]).replace("\n", " "))
    host_tip = _strip_emojis(str(llm_copy.get("host_tip") or blueprint["default_host_tip"]).replace("\n", " "))
    explanation = _strip_emojis(str(llm_copy.get("explanation") or blueprint["default_explanation"]).replace("\n", " "))

    forbidden = blueprint.get("forbidden_in_prompt") or []
    if _contains_leaked_answer(prompt, forbidden):
        prompt = blueprint["default_prompt"]
    if _contains_leaked_answer(host_tip, forbidden):
        host_tip = blueprint["default_host_tip"]

    # Keep visual elements, choices, and answer 100% deterministic so counts/rules are always exact
    return {
        "mode_id": blueprint["mode_id"],
        "game_mode": blueprint["game_mode"],
        "category_tag": blueprint["category_tag"],
        "play_badge": blueprint["play_badge"],
        "quest_banner": quest_banner,
        "day_badge": day_badge,
        "visual_type": blueprint["visual_type"],
        "visual_lines": blueprint["visual_lines"],
        "prompt": prompt,
        "choice_a": blueprint["choices"][0],
        "choice_b": blueprint["choices"][1],
        "choice_c": blueprint["choices"][2],
        "host_tip": host_tip,
        "answer": blueprint["answer"],
        "explanation": explanation,
        "updated_at": datetime.now().strftime("%B %d, %I:%M %p"),
    }


def save_output(out_data, output_path, history, history_key):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    temp_file = output_path + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(out_data, f, indent=2, ensure_ascii=False)
    os.replace(temp_file, output_path)
    try:
        os.chmod(output_path, 0o666)
    except OSError:
        pass
    history.append(history_key)
    save_history(history)


def main():
    parser = argparse.ArgumentParser(description="Generate a 4-year-old Brain Spark puzzle for TRMNL.")
    parser.add_argument("--mode", type=int, choices=range(6), default=None, help="Force a specific mode (0-5).")
    parser.add_argument("--dry-run", action="store_true", help="Print JSON to stdout without writing files.")
    parser.add_argument("--no-llm", action="store_true", help="Use built-in deterministic copy without API calls.")
    args = parser.parse_args()

    today_obj = date.today()
    day_badge, quest_banner = get_day_badge(today_obj)
    history = [] if args.dry_run else load_history()
    blueprint = build_little_quest_blueprint(forced_mode=args.mode, recent_keys=history[-25:])

    use_kids = random.random() < 0.70
    if use_kids:
        cast_rule = f"Include '{KID_1_NAME}' and '{KID_2_NAME}' playfully in 'prompt' (e.g., 'Help {KID_1_NAME} and {KID_2_NAME} count...')."
    else:
        cast_rule = f"Do NOT use the names {KID_1_NAME} or {KID_2_NAME}; address the little explorer directly."

    system_prompt = (
        "You write warm, super-clear, playful copy for a 4-year-old's daily e-ink puzzle board "
        "that they can do solo or with their 2nd-grade sibling as the 'Game Host'. "
        "Output ONLY valid JSON with these exact keys: "
        '{"prompt": "STRING", "host_tip": "STRING", "explanation": "STRING"}\n'
        "Rules:\n"
        f"- {cast_rule}\n"
        "- 'prompt': 1 short, cheerful sentence (max 80 characters). Simple words! Never leak the answer.\n"
        "- 'host_tip': 1 short sentence for the 2nd grader helping or hosting (max 85 characters). Never leak the answer.\n"
        "- 'explanation': 1 cheerful sentence confirming the answer (max 75 characters).\n"
        "- Never output Unicode emojis; use plain words (or keep any :icon: token already given)."
    )
    user_prompt = (
        f"Today is {today_obj.strftime('%A, %B %d')} ({day_badge}). "
        f"Game: {blueprint['game_mode']}. "
        f"Instruction: {blueprint['llm_instruction']}"
    )

    llm_copy = None
    model_label = "deterministic"

    if not args.no_llm:
        # 1. Primary: Gemini API
        if GEMINI_API_KEY:
            try:
                gemini_models = get_available_gemini_models() or GEMINI_FALLBACK_MODELS
            except Exception as e:
                print(f"Gemini model discovery error: {e}", file=sys.stderr)
                gemini_models = GEMINI_FALLBACK_MODELS

            for model_id in gemini_models:
                try:
                    llm_copy = call_gemini(model_id, system_prompt, user_prompt)
                    model_label = f"gemini/{model_id}"
                    break
                except urllib.error.HTTPError as e:
                    detail = e.read().decode("utf-8", errors="replace").strip().replace("\n", " ")[:200]
                    print(f"Skipping gemini/{model_id}: {e} ({detail})", file=sys.stderr)
                except Exception as e:
                    print(f"Skipping gemini/{model_id}: {e}", file=sys.stderr)

        # 2. Fallback: Groq API
        if llm_copy is None and GROQ_API_KEY:
            try:
                groq_models = get_available_groq_models()
            except Exception as e:
                print(f"Groq model discovery error: {e}", file=sys.stderr)
                groq_models = []

            for model_id in groq_models:
                try:
                    llm_copy = call_groq(model_id, system_prompt, user_prompt)
                    model_label = f"groq/{model_id}"
                    break
                except Exception as e:
                    print(f"Skipping groq/{model_id}: {e}", file=sys.stderr)

    # Graceful deterministic fallback if offline or APIs are rate-limited
    if not isinstance(llm_copy, dict):
        llm_copy = {}

    out_data = build_final_payload(blueprint, llm_copy, day_badge, quest_banner)

    if args.dry_run:
        print(json.dumps(out_data, indent=2, ensure_ascii=False))
        return

    save_output(out_data, OUTPUT_FILE, history, blueprint["history_key"])
    cast_tag = f"{KID_1_NAME} & {KID_2_NAME}" if use_kids else "General"
    print(f"[{datetime.now()}] Generated ({model_label} | {out_data['game_mode']} | {cast_tag}): {out_data['prompt']}")


if __name__ == "__main__":
    main()

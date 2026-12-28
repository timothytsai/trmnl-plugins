#!/usr/bin/env python3
import argparse
import json
import os
import random
import re
import sys
import urllib.request
import urllib.error
from datetime import datetime, date

# ================= CONFIGURATION =================
def load_env_var(var_names):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    env_candidates = [
        os.path.join(script_dir, ".env"),
        os.path.join(os.path.dirname(script_dir), ".env"),
        "/volume1/docker/trmnl/.env",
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
DATA_DIR = load_env_var(("DATA_DIR",)) or "/volume1/docker/trmnl/data"

OUTPUT_FILE = os.path.join(DATA_DIR, "brain_quest.json")
HISTORY_FILE = os.path.join(DATA_DIR, "brain_quest_history.json")
HISTORY_MAX_ITEMS = 80
HISTORY_MAX_MODES = 12
HISTORY_MAX_THEMES = 12
NUM_MODES = 12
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

# MCPS 2026-2027 Non-School Days (translated into kid-friendly status badges)
MCPS_HOLIDAYS = {
    "2026-09-07": "Labor Day • No School!",
    "2026-09-21": "No School Today • Bonus Quest!",
    "2026-10-16": "No School Today • Bonus Quest!",
    "2026-11-02": "No School Today • Bonus Quest!",
    "2026-11-03": "Election Day • No School!",
    "2026-11-26": "Happy Thanksgiving • No School!",
    "2026-11-27": "Thanksgiving Break • No School!",
    "2026-12-24": "Winter Break Adventure!",
    "2026-12-25": "Winter Break Adventure!",
    "2026-12-28": "Winter Break Adventure!",
    "2026-12-29": "Winter Break Adventure!",
    "2026-12-30": "Winter Break Adventure!",
    "2026-12-31": "Winter Break Adventure!",
    "2027-01-01": "Happy New Year • No School!",
    "2027-01-18": "MLK Jr. Day • No School!",
    "2027-01-25": "No School Today • Bonus Quest!",
    "2027-02-15": "Presidents' Day • No School!",
    "2027-03-09": "No School Today • Bonus Quest!",
    "2027-03-26": "Spring Break Adventure!",
    "2027-03-29": "Spring Break Adventure!",
    "2027-03-30": "Spring Break Adventure!",
    "2027-03-31": "Spring Break Adventure!",
    "2027-04-01": "Spring Break Adventure!",
    "2027-04-02": "Spring Break Adventure!",
    "2027-04-12": "No School Today • Bonus Quest!",
    "2027-04-22": "No School Today • Bonus Quest!",
    "2027-05-17": "No School Today • Bonus Quest!",
    "2027-05-31": "Memorial Day • No School!",
}

MCPS_SPECIAL_DAYS = {
    "2026-11-23": "Half-Day Adventure! (Early Release)",
    "2026-11-24": "Half-Day Adventure! (Early Release)",
    "2026-11-25": "Half-Day Adventure! (Early Release)",
    "2026-12-23": "Half-Day Adventure! (Early Release)",
    "2027-02-26": "Half-Day Adventure! (Early Release)",
    "2027-06-11": "Last Day of School Celebration!",
}

# MCPS Grade 2 Curriculum Pacing (hidden under the hood to guide math/logic difficulty)
PACING_CALENDAR = [
    ("2026-08-24", "2026-09-25", "Sums/differences within 20, even/odd numbers, and 5x5 arrays."),
    ("2026-09-26", "2026-10-23", "Hundreds, tens, ones, expanded form, and skip-counting by 5s, 10s, 100s."),
    ("2026-10-24", "2026-11-25", "2-digit addition/subtraction within 100, composing/decomposing tens, and missing numbers."),
    ("2026-11-26", "2026-12-23", "Measuring length in cm/m and in/ft, estimation, and number line jumps within 100."),
    ("2027-01-04", "2027-02-12", "Mental +/- 10 or 100 and 3-digit place value puzzles."),
    ("2027-02-13", "2027-03-26", "Counting coins (quarters, dimes, nickels, pennies) and telling time to 5 minutes."),
    ("2027-03-27", "2027-05-07", "Polygons, cubes, and splitting shapes into halves, thirds, and fourths."),
    ("2027-05-08", "2027-06-18", "Rows/columns in rectangles, repeated addition, and Grade 2 logic puzzles."),
]

SKIP_KEYWORDS = (
    "whisper", "guard", "tts", "audio", "embedding",
    "vision", "orpheus", "playai", "allam", "compound", "prompt-guard"
)

# Tailored family interests used to theme game titles, stories, and narrators
# Note: 'nasa' (Space Travel / Missions) is weighted 5x heavier than general 'space'
INTEREST_THEMES = [
    {
        "id": "space",
        "label": "Space",
        "weight": 0.5,
        "titles": ["Galaxy Quest", "Starfield Lab", "Deep Space Watch"],
        "narrator": "an astronomer charting distant stars and planets",
        "setting": "spotting distant planets, moons, and galaxies",
        "rule_hook": "decoding a deep-space telescope signal",
    },
    {
        "id": "nasa",
        "label": "NASA & Space Travel",
        "weight": 2.5,
        "titles": ["Spaceflight Mission", "NASA Mission Control", "Lunar Lander Quest", "Orbital Docking"],
        "narrator": "the NASA Flight Director guiding a crewed spacecraft",
        "setting": "launching rockets, docking capsules at the space station, and piloting lunar landers",
        "rule_hook": "calibrating a NASA spacecraft thruster dial",
    },
    {
        "id": "penguins",
        "label": "Penguins",
        "titles": ["Penguin March", "Antarctic Waddle", "Emperor Colony"],
        "narrator": "a brave Emperor Penguin scout on the ice",
        "setting": "waddling across icy Antarctica with penguins",
        "rule_hook": "reading an Antarctic penguin-tracker sensor",
    },
    {
        "id": "eagle",
        "label": "Bald Eagles",
        "titles": ["Bald Eagle Eye", "Bald Eagle Soar", "Talon Trail"],
        "narrator": "a sharp-eyed Bald Eagle soaring over rivers and mountain peaks",
        "setting": "spotting Bald Eagles gliding high above rivers and nesting in tall pines",
        "rule_hook": "tracking a Bald Eagle's dive altitude on a field monitor",
    },
    {
        "id": "aviation",
        "label": "Aviation",
        "titles": ["Cockpit Co-Pilot", "Runway Radar", "Skyway Navigator"],
        "narrator": "an airplane pilot checking the cockpit instruments",
        "setting": "flying through the clouds and reading flight dials",
        "rule_hook": "checking the cockpit altimeter dial",
    },
    {
        "id": "outdoors",
        "label": "Outdoors Skills",
        "titles": ["Trailblazer Compass", "Campfire Quest", "Ranger Field Guide"],
        "narrator": "a wise Park Ranger with a map and compass",
        "setting": "navigating forest trails, tying knots, and camping outdoors",
        "rule_hook": "cracking a Park Ranger's trail-marker cipher",
    },
    {
        "id": "music",
        "label": "Music",
        "titles": ["Maestro's Melody", "Rhythm Quest", "Symphony Code"],
        "narrator": "Maestro Tempo leading a grand orchestra",
        "setting": "composing beats, notes, and melodies in a concert hall",
        "rule_hook": "tuning an orchestra metronome dial",
    },
    {
        "id": "moomin",
        "label": "Moomin",
        "titles": ["Moominvalley Quest", "Hobgoblin's Hat", "Snufkin's Trail"],
        "narrator": "Moomintroll and Snufkin in peaceful Moominvalley",
        "setting": "exploring Moominvalley bridges, woods, and cozy discoveries",
        "rule_hook": "testing how the Hobgoblin's magic hat transforms numbers",
    },
    {
        "id": "disney",
        "label": "Disney",
        "titles": ["Storybook Castle", "Wishing Star Quest", "Enchanted Code"],
        "narrator": "a cheerful storybook narrator at an enchanted castle",
        "setting": "unlocking whimsical fairy-tale doors and wishing stars",
        "rule_hook": "turning an enchanted castle clock dial",
    },
    {
        "id": "marvel",
        "label": "Marvel",
        "titles": ["Hero HQ Code", "Stark Lab Puzzle", "Web-Slinger Quest"],
        "narrator": "a superhero team captain at Hero HQ",
        "setting": "testing superhero gadgets and protecting the city",
        "rule_hook": "calibrating a Stark Lab power converter",
    },
    {
        "id": "american_revolution",
        "label": "American Revolution",
        "titles": ["Liberty Bell Code", "Midnight Ride", "Patriot Cipher"],
        "narrator": "a 1776 colonial messenger riding with a glowing lantern",
        "setting": "delivering secret 1776 lantern dispatches for liberty",
        "rule_hook": "cracking a 1776 Patriot number cipher",
    },
    {
        "id": "public_transit",
        "label": "Public Transportation",
        "titles": ["WMATA Metro Express", "Red Line Boss", "Metro & Bus Quest"],
        "narrator": "the friendly WMATA Metro train operator",
        "setting": "riding DC's WMATA Metro (use real WMATA stations like Shady Grove, Rockville, Bethesda, Metro Center, Union Station, or Silver Spring if mentioning stops) and city buses",
        "rule_hook": "decoding a WMATA Red Line signal board",
    },
    {
        "id": "tiny_chef",
        "label": "Tiny Chef",
        "titles": ["Tiny Chef's Kitchen", "Tree-Stump Bakery", "Mini Recipe Quest"],
        "narrator": "Tiny Chef cooking miniature snacks in his tree-stump kitchen",
        "setting": "measuring tiny ingredients in Tiny Chef's miniature kitchen",
        "rule_hook": "adjusting Tiny Chef's miniature oven timer",
    },
    {
        "id": "werner_herzog",
        "label": "Werner Herzog",
        "titles": ["Herzog's Field Log", "Dramatic Nature", "Werner's Expedition"],
        "narrator": "filmmaker Werner Herzog speaking in a funny, overly dramatic documentary voice",
        "setting": "filming a dramatic, poetic nature documentary about penguins, volcanoes, or the cosmos",
        "rule_hook": "decoding a mysterious pattern in Herzog's expedition field log",
    },
    {
        "id": "volcanoes",
        "label": "Volcanoes",
        "titles": ["Volcano Watch", "Magma Lab", "Lava Flow Code"],
        "narrator": "a volcanologist monitoring a rumbling volcano",
        "setting": "studying lava tubes, magma chambers, and volcanic rocks",
        "rule_hook": "reading a volcano seismograph gauge",
    },
    {
        "id": "civil_disobedience",
        "label": "Civil Disobedience",
        "titles": ["Peaceful Stand", "Fairness March", "Courage Quest"],
        "narrator": "a courageous community leader organizing a peaceful march for fairness",
        "setting": "standing up peacefully for fair rules and kindness to all",
        "rule_hook": "cracking a secret rally-sign code for a peaceful march",
    },
]


def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return {
                "modes": [m for m in data.get("modes", []) if isinstance(m, int)],
                "themes": [t for t in data.get("themes", []) if isinstance(t, str)],
                "items": [i for i in data.get("items", []) if isinstance(i, str)],
            }
    except Exception:
        pass
    return {"modes": [], "themes": [], "items": []}


def save_history(history):
    try:
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
        trimmed = {
            "modes": history.get("modes", [])[-HISTORY_MAX_MODES:],
            "themes": history.get("themes", [])[-HISTORY_MAX_THEMES:],
            "items": history.get("items", [])[-HISTORY_MAX_ITEMS:],
        }
        tmp = HISTORY_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(trimmed, f, indent=2)
        os.replace(tmp, HISTORY_FILE)
        os.chmod(HISTORY_FILE, 0o666)
    except Exception as e:
        print(f"History save error: {e}", file=sys.stderr)


def _pick_theme(preferred_ids=None, recent_themes=None):
    pool = INTEREST_THEMES
    if preferred_ids:
        filtered = [t for t in INTEREST_THEMES if t["id"] in preferred_ids]
        if filtered:
            pool = filtered
    if recent_themes:
        fresh = [t for t in pool if t["id"] not in recent_themes]
        if fresh:
            pool = fresh
    weights = [t.get("weight", 1.0) for t in pool]
    return random.choices(pool, weights=weights, k=1)[0]


def _choose_fresh(pool, key_fn, recent_items):
    if recent_items:
        fresh = [item for item in pool if key_fn(item) not in recent_items]
        if fresh:
            return random.choice(fresh)
    return random.choice(pool)


def _make_unique_int_options(ans, offsets):
    options = [ans]
    for o in offsets:
        cand = ans + o
        if cand > 0 and cand not in options:
            options.append(cand)
        if len(options) == 4:
            break
    step = 1
    while len(options) < 4:
        for cand in (ans + step, ans - step):
            if cand > 0 and cand not in options:
                options.append(cand)
                if len(options) == 4:
                    break
        step += 1
    random.shuffle(options)
    return options


def build_quest_blueprint(forced_mode=None, history=None):
    # Calibrated for advanced Grade 2 / early Grade 3 enrichment
    history = history or {"modes": [], "themes": [], "items": []}
    recent_modes = set(history.get("modes", [])[-3:])
    recent_themes = set(history.get("themes", [])[-2:])
    recent_items = set(history.get("items", [])[-HISTORY_MAX_ITEMS:])

    if forced_mode is not None:
        mode_idx = forced_mode
    else:
        avail_modes = [m for m in range(NUM_MODES) if m not in recent_modes]
        mode_idx = random.choice(avail_modes or list(range(NUM_MODES)))

    item_key = ""
    fallback_q = ""
    fallback_exp = ""

    if mode_idx == 0:
        # Verbal Analogies (Tier-2 vocab + interest-tailored relationships)
        category_tag = "WORD QUEST"
        analogy_themes = [
            # (w1, w2, prompt_word, answer, distractors, rule_hint, preferred_theme_ids)
            ("Warm", "Scorching", "Cool", "Freezing", ["Damp", "Breezy", "Mild"], "mild to extreme temperature", ["volcanoes", "penguins"]),
            ("Whisper", "Shout", "Tiptoe", "Sprint", ["Stroll", "Sit", "Nap"], "quiet/slow to loud/fast", ["music", "moomin"]),
            ("Ancient", "Modern", "Fragile", "Sturdy", ["Glass", "Light", "Old"], "antonyms (opposites)", ["marvel", "american_revolution"]),
            ("Drought", "Dry", "Flood", "Soaked", ["Cloudy", "Sandy", "Windy"], "weather event to its effect", ["outdoors", "moomin"]),
            ("Compass", "Direction", "Scale", "Weight", ["Length", "Time", "Heat"], "tool to what it measures", ["outdoors", "tiny_chef"]),
            ("Leaf", "Tree", "Petal", "Flower", ["Root", "Stem", "Seed"], "part to its whole", ["outdoors", "moomin"]),
            ("Author", "Book", "Composer", "Song", ["Painting", "Stage", "Violin"], "creator to what they create", ["music", "disney"]),
            ("Herd", "Cows", "Flock", "Birds", ["Fish", "Bees", "Wolves"], "group name to animal", ["eagle", "penguins"]),
            ("Damp", "Wet", "Chilly", "Cold", ["Hot", "Rainy", "Cozy"], "synonyms (similar meaning)", ["penguins", "outdoors"]),
            ("Pupil", "School", "Patient", "Hospital", ["Medicine", "Doctor", "Siren"], "person to place they visit", None),
            ("Acorn", "Oak", "Tadpole", "Frog", ["Minnow", "Turtle", "Pond"], "young form to adult", ["outdoors"]),
            ("Shallow", "Deep", "Narrow", "Wide", ["Long", "Tall", "Flat"], "antonyms (opposites)", ["public_transit", "volcanoes"]),
            ("Baker", "Oven", "Astronomer", "Telescope", ["Planet", "Rocket", "Star"], "worker to main tool", ["space", "nasa", "tiny_chef"]),
            ("Nectar", "Bee", "Bamboo", "Panda", ["Forest", "Stalk", "Bear"], "main food to animal", None),
            # Tailored to family interests
            ("Astronaut", "Spacecraft", "Pilot", "Airplane", ["Harbor", "Tunnel", "Cave"], "crew member to the craft they fly", ["nasa", "aviation"]),
            ("Booster", "Liftoff", "Parachute", "Splashdown", ["Orbit", "Telescope", "Crater"], "spaceflight gear to its mission phase", ["nasa"]),
            ("Rocket", "Launchpad", "Train", "Station", ["Highway", "Dock", "Hangar"], "vehicle to where it departs", ["nasa", "public_transit"]),
            ("Flipper", "Penguin", "Talon", "Bald Eagle", ["Whale", "Turtle", "Snake"], "body part to the bird that uses it", ["penguins", "eagle"]),
            ("Magma", "Underground", "Lava", "Surface", ["Sky", "Trench", "Glacier"], "molten rock to where it is found", ["volcanoes"]),
            ("Bus", "Road", "Subway", "Tunnel", ["Cloud", "Ocean", "Trail"], "transit vehicle to its pathway", ["public_transit"]),
            ("Director", "Film", "Composer", "Symphony", ["Camera", "Curtain", "Ticket"], "artist to what they create", ["werner_herzog", "music"]),
            ("Lantern", "Signal", "Shield", "Protect", ["Attack", "Write", "Ring"], "object to its main purpose", ["american_revolution", "marvel"]),
            ("Dormant", "Sleeping", "Active", "Erupting", ["Frozen", "Hidden", "Solid"], "volcano state to its meaning", ["volcanoes", "werner_herzog"]),
            ("Whisk", "Blend", "Compass", "Navigate", ["Pitch", "Cook", "Snip"], "tool to the action it performs", ["tiny_chef", "outdoors"]),
            ("Boycott", "Peaceful", "Riot", "Chaotic", ["Calm", "United", "Legal"], "protest type to its nature", ["civil_disobedience"]),
            ("Telescope", "Stars", "Radar", "Planes", ["Rocks", "Fish", "Roots"], "instrument to what it tracks", ["space", "aviation", "nasa"]),
            ("Ticket", "Passenger", "Baton", "Conductor", ["Singer", "Painter", "Chef"], "item to the person who uses it", ["public_transit", "music"]),
        ]
        w1, w2, prompt_word, ans, distractors, rule_hint, pref_themes = _choose_fresh(
            analogy_themes, lambda x: f"analogy:{x[0]}:{x[2]}", recent_items
        )
        item_key = f"analogy:{w1}:{prompt_word}"
        theme = _pick_theme(pref_themes, recent_themes)
        game_mode = random.choice(theme["titles"])
        options = [ans] + distractors
        random.shuffle(options)
        correct_letter = "ABCD"[options.index(ans)]
        opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
        puzzle_notation = f"{w1} : {w2} :: {prompt_word} : [ ? ]"
        fallback_q = f"Crack the word connection! {puzzle_notation}"
        fallback_exp = f"Both pairs follow the same rule: {rule_hint}."
        instruction = (
            f"Theme: {theme['label']} ({theme['setting']}). "
            f"Create a playful word-connection riddle inside this theme. "
            f"You MUST include this exact analogy notation inside 'question': '{puzzle_notation}'. "
            f"Use these exact 4 choices: {opts_str}. "
            f"The correct answer MUST be '{correct_letter}) {ans}' (Relationship: {rule_hint})."
        )

    elif mode_idx == 1:
        # Number Sequences (advanced Grade 2 / early Grade 3 patterns)
        category_tag = "NUMBER TRAIL"
        theme = _pick_theme(recent_themes=recent_themes)
        game_mode = random.choice(theme["titles"])
        pattern_kind = random.choice(["const", "const", "alternating", "growing", "mult_div", "hundreds"])
        if pattern_kind == "alternating":
            a, b = random.choice([(2, 5), (3, 6), (4, 10), (10, -3), (8, -2), (5, -1), (6, 4)])
            start = random.randint(12, 48)
            n1 = start
            n2 = n1 + a
            n3 = n2 + b
            n4 = n3 + a
            ans = n4 + b
            b_str = f"add {b}" if b > 0 else f"subtract {abs(b)}"
            rule_text = f"alternate add {a}, then {b_str}"
        elif pattern_kind == "growing":
            start = random.randint(4, 30)
            base_inc = random.choice([1, 2, 3])
            n1 = start
            n2 = n1 + base_inc
            n3 = n2 + (base_inc + 1)
            n4 = n3 + (base_inc + 2)
            ans = n4 + (base_inc + 3)
            rule_text = f"add {base_inc}, +{base_inc+1}, +{base_inc+2}, +{base_inc+3}"
        elif pattern_kind == "mult_div":
            seq_pool = [
                (3, 6, 12, 24, 48, "double each number"),
                (4, 8, 16, 32, 64, "double each number"),
                (5, 10, 20, 40, 80, "double each number"),
                (80, 40, 20, 10, 5, "cut each number in half"),
                (96, 48, 24, 12, 6, "cut each number in half"),
                (64, 32, 16, 8, 4, "cut each number in half"),
            ]
            n1, n2, n3, n4, ans, rule_text = random.choice(seq_pool)
        elif pattern_kind == "hundreds":
            step = random.choice([10, 15, 25, -10, -15])
            if step > 0:
                start = random.choice([175, 180, 185, 270, 285, 375])
                rule_text = f"add {step} each step across the hundred"
            else:
                start = random.choice([220, 225, 315, 320, 415])
                rule_text = f"subtract {abs(step)} each step across the hundred"
            n1, n2, n3, n4, ans = start, start + step, start + 2 * step, start + 3 * step, start + 4 * step
        else:
            step = random.choice([7, 8, 9, 11, 12, 15, -6, -7, -8, -9, -12])
            if step > 0:
                start = random.randint(14, 65)
                rule_text = f"add {step} each step"
            else:
                start = random.randint(60, 115)
                rule_text = f"subtract {abs(step)} each step"
            n1, n2, n3, n4, ans = start, start + step, start + 2 * step, start + 3 * step, start + 4 * step

        offsets = random.sample([-6, -4, -3, -2, -1, 1, 2, 3, 4, 6, 8], 5)
        options = _make_unique_int_options(ans, offsets)
        correct_letter = "ABCD"[options.index(ans)]
        opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
        puzzle_notation = f"{n1}, {n2}, {n3}, {n4}, [ ? ]"
        item_key = f"seq:{pattern_kind}:{n1}:{n2}"
        fallback_q = f"What number comes next on the trail? {puzzle_notation}"
        fallback_exp = f"The pattern is: {rule_text}."
        instruction = (
            f"Theme: {theme['label']} ({theme['setting']}). "
            f"Frame this exact number sequence as a fun challenge in this theme. "
            f"You MUST include this exact sequence notation inside 'question': '{puzzle_notation}'. "
            f"Use these exact 4 choices: {opts_str}. "
            f"The correct answer MUST be '{correct_letter}) {ans}' (Rule: {rule_text})."
        )

    elif mode_idx == 2:
        # Balanced Equations (compensation, mixed ops, repeated addition)
        category_tag = "BALANCE CODE"
        theme = _pick_theme(recent_themes=recent_themes)
        game_mode = random.choice(theme["titles"])
        eq_kind = random.choice(["mixed_sub_left", "mixed_sub_right", "compensation", "repeated_add"])
        if eq_kind == "mixed_sub_left":
            a = random.randint(42, 85)
            b = random.randint(14, 29)
            total = a - b
            c = random.randint(10, total - 6)
            ans = total - c
            puzzle_notation = f"[ {a} - {b} ] = [ {c} + ? ]"
            reason_str = f"because {a} - {b} = {total}, and {c} + {ans} = {total}"
        elif eq_kind == "mixed_sub_right":
            a = random.randint(18, 42)
            b = random.randint(9, 25)
            total = a + b
            c = total + random.randint(8, 24)
            ans = c - total
            puzzle_notation = f"[ {a} + {b} ] = [ {c} - ? ]"
            reason_str = f"because {a} + {b} = {total}, and {c} - {ans} = {total}"
        elif eq_kind == "compensation":
            a = random.choice([28, 38, 48, 59, 68, 29, 49])
            delta = random.choice([2, 3, -2, -3])
            c = a + delta
            b = random.randint(15, 37)
            ans = b - delta
            puzzle_notation = f"[ {a} + {b} ] = [ {c} + ? ]"
            reason_str = f"both sides equal {a + b}; since {a} shifted by {delta:+d} to {c}, {b} shifts by {-delta:+d} to {ans}"
        else:
            k = random.randint(4, 9)
            reps = random.choice([3, 4])
            total = k * reps
            c = random.randint(6, total - 5)
            ans = total - c
            lhs = " + ".join([str(k)] * reps)
            puzzle_notation = f"[ {lhs} ] = [ {c} + ? ]"
            reason_str = f"because {lhs} = {total}, and {c} + {ans} = {total}"

        offsets = random.sample([-5, -3, -2, -1, 1, 2, 3, 4, 6], 5)
        options = _make_unique_int_options(ans, offsets)
        correct_letter = "ABCD"[options.index(ans)]
        opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
        item_key = f"eq:{eq_kind}:{ans}"
        fallback_q = f"Balance both sides of the code! {puzzle_notation}"
        fallback_exp = reason_str.capitalize() + "."
        instruction = (
            f"Theme: {theme['label']} ({theme['setting']}). "
            f"Frame this exact balanced equation as matching two sides equally in this theme. "
            f"You MUST include this exact equation notation inside 'question': '{puzzle_notation}'. "
            f"Use these exact 4 choices: {opts_str}. "
            f"The correct answer MUST be '{correct_letter}) {ans}' ({reason_str})."
        )

    elif mode_idx == 3:
        # Figure Analogies (2-attribute compound & relational nonverbal rules)
        category_tag = "SHAPE LAB"
        theme = _pick_theme(["space", "nasa", "aviation", "marvel", "volcanoes", "moomin", "music", "tiny_chef", "werner_herzog", "disney"], recent_themes)
        game_mode = random.choice(theme["titles"])
        shape_rules = [
            ("△", "▲▲", "○", "●●", ["●", "○○", "●●", "▲●"], "fills the shape solid AND doubles it"),
            ("▲", "△△", "●", "○○", ["○", "○○", "●●", "△○"], "makes the shape hollow AND doubles it"),
            ("■○", "●□", "▲☆", "★△", ["△★", "★△", "▲★", "☆△"], "swaps the two shapes AND flips solid/hollow"),
            ("▲●", "▲●▲", "★◆", "★◆★", ["★◆", "◆★◆", "★◆★", "★★◆"], "mirrors the first shape onto the end"),
            ("▲●▲", "●▲●", "★◆★", "◆★◆", ["★◆★", "◆★◆", "◆◆★", "★◆◆"], "trades the outer shapes with the middle shape"),
            ("▲", "●▲●", "★", "●★●", ["★●", "●★●", "★★", "★●★"], "wraps a ● on both sides"),
            ("◆◆◆", "◇", "★★★", "☆", ["★", "☆", "☆☆", "★★"], "shrinks 3 solid shapes into 1 hollow shape"),
            ("□■□", "■□■", "○●○", "●○●", ["○●○", "●●○", "●○●", "○○●"], "flips every shape between hollow and solid"),
            ("☆", "★☆", "△", "▲△", ["▲△", "△▲", "▲▲", "△△"], "adds a solid twin right in front"),
            ("■●", "●■●", "▲★", "★▲★", ["★▲★", "▲★▲", "★★▲", "▲★★"], "puts the second shape on both sides"),
        ]
        s_in1, s_out1, s_in2, ans, raw_opts, rule_desc = _choose_fresh(
            shape_rules, lambda x: f"shape:{x[0]}:{x[1]}", recent_items
        )
        item_key = f"shape:{s_in1}:{s_out1}"
        options = raw_opts[:]
        random.shuffle(options)
        correct_letter = "ABCD"[options.index(ans)]
        opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
        puzzle_notation = f"{s_in1} : {s_out1} :: {s_in2} : [ ? ]"
        fallback_q = f"Decode the shape transform! {puzzle_notation}"
        fallback_exp = f"The rule {rule_desc}."
        instruction = (
            f"Theme: {theme['label']} ({theme['setting']}). "
            f"Frame this exact 1-bit monochrome shape transformation inside this theme. "
            f"You MUST include this exact figure analogy notation inside 'question': '{puzzle_notation}'. "
            f"Use these exact 4 choices: {opts_str}. "
            f"The correct answer MUST be '{correct_letter}) {ans}' (Rule: it {rule_desc})."
        )

    elif mode_idx == 4:
        # Odd-One-Out Classification (Word & Number)
        category_tag = "MYSTERY CLUE"
        if random.random() < 0.6:
            spy_sets = [
                (["Whale", "Dolphin", "Seal", "Shark"], "ocean mammals", "Shark", "Shark is a fish while the other three are mammals", ["penguins", "werner_herzog"]),
                (["Whisper", "Murmur", "Mutter", "Shout"], "quiet ways of speaking", "Shout", "Shout is loud while the other three mean speaking softly", ["music", "moomin"]),
                (["Compass", "Map", "Globe", "Backpack"], "navigation tools", "Backpack", "Backpack carries gear while the others help find directions", ["outdoors", "aviation"]),
                (["Oak", "Maple", "Pine", "Cactus"], "trees", "Cactus", "Cactus is a desert plant while the other three are trees", ["outdoors", "moomin"]),
                (["Inch", "Foot", "Yard", "Pound"], "units of length", "Pound", "Pound measures weight while the other three measure length", ["tiny_chef", "outdoors"]),
                (["Solid", "Liquid", "Gas", "Shadow"], "states of matter", "Shadow", "Shadow is blocked light while the others are states of matter", ["volcanoes", "space"]),
                (["Square", "Rectangle", "Triangle", "Cube"], "flat 2D shapes", "Cube", "Cube is a 3D solid while the other three are flat 2D shapes", ["nasa", "marvel"]),
                (["Mars", "Earth", "Venus", "Moon"], "planets", "Moon", "Moon orbits Earth while the other three are planets", ["space", "nasa"]),
                # Interest-tailored classification sets
                (["Penguin", "Bald Eagle", "Owl", "Bat"], "birds", "Bat", "Bat is a flying mammal while the other three are birds", ["penguins", "eagle"]),
                (["Jet", "Helicopter", "Glider", "Subway"], "flying aircraft", "Subway", "Subway travels underground while the others fly", ["aviation", "public_transit"]),
                (["Subway", "Bus", "Commuter Rail", "Race Car"], "public transit rides", "Race Car", "Race Car isn't public transit for everyday commuters", ["public_transit"]),
                (["Magma", "Basalt", "Volcanic Ash", "Glacier"], "volcano materials", "Glacier", "Glacier is frozen ice while the others come from volcanoes", ["volcanoes", "penguins"]),
                (["Violin", "Guitar", "Banjo", "Trumpet"], "string instruments", "Trumpet", "Trumpet is a brass horn while the others use strings", ["music"]),
                (["Quill", "Lantern", "Liberty Bell", "Satellite"], "1776 colonial items", "Satellite", "Satellite is modern space tech, not from 1776", ["american_revolution", "nasa"]),
                (["March", "Sit-in", "Boycott", "Cannon"], "peaceful protests", "Cannon", "Cannon is a weapon while the others are peaceful actions", ["civil_disobedience"]),
                (["Whisk", "Mixing Bowl", "Skillet", "Compass"], "kitchen tools", "Compass", "Compass is for trails while Tiny Chef cooks with the others", ["tiny_chef", "outdoors"]),
            ]
            items, group_theme, spy, reason, pref_themes = _choose_fresh(
                spy_sets, lambda x: f"oddword:{x[2]}", recent_items
            )
            item_key = f"oddword:{spy}"
            theme = _pick_theme(pref_themes, recent_themes)
            game_mode = random.choice(theme["titles"])
            options = items[:]
            random.shuffle(options)
            correct_letter = "ABCD"[options.index(spy)]
            opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
            ans = spy
            fallback_q = "Three of these four clues share a secret link. Which one does NOT belong?"
            fallback_exp = reason + "."
            instruction = (
                f"Theme: {theme['label']} ({theme['setting']}). "
                f"Frame an 'odd-one-out' mystery where 3 items are {group_theme} and 1 does NOT belong. "
                f"Ask which choice does NOT belong with the other three! "
                f"Do NOT call all 4 items '{group_theme}' (say 'four clues' or 'four items'). "
                f"Use these exact 4 choices: {opts_str}. "
                f"The correct answer MUST be '{correct_letter}) {spy}' ({reason})."
            )
        else:
            theme = _pick_theme(recent_themes=recent_themes)
            game_mode = random.choice(theme["titles"])
            num_rules = [
                ([25, 34, 61], 45, "the other three numbers have digits that add up to 7"),
                ([18, 36, 54], 42, "the other three numbers have digits that add up to 9"),
                ([12, 16, 24], 18, "18 is not a multiple of 4 like the other three"),
                ([15, 21, 27], 25, "25 is not a multiple of 3 like the other three"),
                ([72, 83, 61], 49, "49 is the only one where the tens digit is smaller than the ones"),
                ([120, 240, 360], 215, "215 is the only number that does not end in 0"),
                ([22, 55, 88], 37, "the other three numbers have matching twin digits"),
            ]
            group, spy_num, reason = _choose_fresh(
                num_rules, lambda x: f"oddnum:{x[1]}", recent_items
            )
            item_key = f"oddnum:{spy_num}"
            options = [str(x) for x in group + [spy_num]]
            random.shuffle(options)
            correct_letter = "ABCD"[options.index(str(spy_num))]
            opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
            puzzle_notation = f"[ {' | '.join(options)} ]"
            ans = str(spy_num)
            fallback_q = f"Number detective! Which number does NOT belong? {puzzle_notation}"
            fallback_exp = reason.capitalize() + "."
            instruction = (
                f"Theme: {theme['label']} ({theme['setting']}). "
                f"Frame a number-detective odd-one-out mystery in this theme. "
                f"You MUST include this exact code group inside 'question': '{puzzle_notation}' and ask which number does NOT belong! "
                f"Use these exact 4 choices: {opts_str}. "
                f"The correct answer MUST be '{correct_letter}) {spy_num}' ({reason})."
            )

    elif mode_idx == 5:
        # Tier-2 Vocabulary Cloze / Missing Word (interest-tailored + classic)
        category_tag = "STORY CLUE"
        cloze_pool = [
            # (sentence_tpl, ans, distractors, reason, preferred_theme_ids)
            ("The desert wind was so [ ___ ] that every puddle vanished by noon.", "parched", ["damp", "frozen", "lush"], "'parched' means completely dried out by heat", ["outdoors"]),
            ("The fragile glass vase was packed in foam so it would stay [ ___ ].", "intact", ["shattered", "dizzy", "loud"], "'intact' means whole and unbroken", ["marvel", "tiny_chef"]),
            ("Because the trail was steep and rocky, the hikers moved at a [ ___ ] pace.", "cautious", ["reckless", "breezy", "sleepy"], "'cautious' means slow and careful to stay safe", ["outdoors"]),
            ("Even though the cave looked tiny outside, the chamber inside was [ ___ ].", "vast", ["tiny", "narrow", "light"], "'vast' means huge, contrasting with 'tiny'", ["volcanoes", "moomin"]),
            ("After hiking five miles without snacks, the explorers felt [ ___ ].", "famished", ["stuffed", "bored", "chilly"], "'famished' means extremely hungry", ["outdoors", "tiny_chef"]),
            ("Because the bridge was [ ___ ], we had to cross the river by boat.", "impassable", ["paved", "sturdy", "polished"], "'impassable' means blocked so you cannot cross", ["moomin", "public_transit"]),
            # Tailored to the 16 interests (Tier-2 vocabulary)
            ("Once the NASA probe left Earth, gravity pulled it into a steady [ ___ ].", "orbit", ["trench", "glacier", "meadow"], "'orbit' is the curved path around a planet or star", ["nasa"]),
            ("During fiery reentry, the capsule's heat shield kept the crew [ ___ ].", "insulated", ["drenched", "fossilized", "weightless"], "'insulated' means protected from extreme heat", ["nasa"]),
            ("Before stepping out for a spacewalk, the crew sealed the [ ___ ] tightly.", "airlock", ["ladder", "anchor", "hammock"], "an 'airlock' keeps cabin air inside during a spacewalk", ["nasa"]),
            ("In subzero winds, Emperor penguins huddle tight to [ ___ ] body heat.", "conserve", ["scatter", "freeze", "discard"], "'conserve' means to save and protect from loss", ["penguins", "werner_herzog"]),
            ("With [ ___ ] eyesight, the Bald Eagle spotted a fish from half a mile up.", "keen", ["blurry", "drowsy", "silent"], "'keen' means extremely sharp and clear", ["eagle"]),
            ("As the plane climbed through bumpy clouds, the pilot watched the [ ___ ].", "altitude", ["anchor", "roots", "recipe"], "'altitude' means height above the ground", ["aviation"]),
            ("When every instrument played in [ ___ ], the concert hall sounded magical.", "harmony", ["static", "traffic", "frost"], "'harmony' means musical notes blending smoothly together", ["music", "disney"]),
            ("Before winter snow blankets Moominvalley, Moomins curl up to [ ___ ].", "hibernate", ["surf", "launch", "sprint"], "'hibernate' means to sleep deeply through winter", ["moomin"]),
            ("Tiny Chef used a bottle cap as a [ ___ ] skillet for his pea pancakes.", "miniature", ["colossal", "stormy", "ancient"], "'miniature' means a tiny, small-scale version", ["tiny_chef"]),
            ("Herzog spoke dramatically as a [ ___ ] penguin marched alone toward the peaks.", "solitary", ["crowded", "noisy", "bouncy"], "'solitary' means all alone, separate from the group", ["werner_herzog", "penguins"]),
            ("Although the volcano slept for decades, scientists knew it was only [ ___ ].", "dormant", ["extinct", "flooded", "weightless"], "'dormant' means resting for now, not gone forever", ["volcanoes"]),
            ("In 1776, riders carried a secret [ ___ ] through the night to warn the town.", "dispatch", ["sofa", "pastry", "balloon"], "'dispatch' means an urgent official message", ["american_revolution"]),
            ("The Red Line Metro train rolled all the way to its final [ ___ ] at Shady Grove.", "terminus", ["sprout", "feather", "ladle"], "'terminus' means the end station of a transit line", ["public_transit"]),
            ("To protest an [ ___ ] rule peacefully, citizens marched together down Main St.", "unjust", ["joyful", "sweet", "cozy"], "'unjust' means unfair and not right", ["civil_disobedience"]),
        ]
        sentence_tpl, ans, distractors, reason, pref_themes = _choose_fresh(
            cloze_pool, lambda x: f"cloze:{x[1]}", recent_items
        )
        item_key = f"cloze:{ans}"
        theme = _pick_theme(pref_themes, recent_themes)
        game_mode = random.choice(theme["titles"])
        options = [ans] + distractors
        random.shuffle(options)
        correct_letter = "ABCD"[options.index(ans)]
        opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
        fallback_q = sentence_tpl
        fallback_exp = reason.capitalize() + "."
        instruction = (
            f"Theme: {theme['label']} ({theme['setting']}). "
            f"Frame this sentence-completion riddle inside this theme. "
            f"You MUST include this exact blanked sentence inside 'question' (you may add a tiny hero intro if total stays <=120 chars): '{sentence_tpl}'. "
            f"Use these exact 4 choices: {opts_str}. "
            f"The correct answer MUST be '{correct_letter}) {ans}' ({reason})."
        )

    elif mode_idx == 6:
        # Number Analogies / Rule Machine (Quantitative Reasoning)
        category_tag = "RULE MACHINE"
        theme = _pick_theme(recent_themes=recent_themes)
        game_mode = random.choice(theme["titles"])
        rule_type = random.choice(["add", "sub", "double_plus", "double_minus", "half"])
        if rule_type == "add":
            delta = random.choice([7, 8, 9, 11, 13, 15, 18])
            inputs = random.sample(range(12, 65), 3)
            p1, p2, p3 = [(x, x + delta) for x in inputs]
            rule_text = f"adds {delta} to each number"
        elif rule_type == "sub":
            delta = random.choice([6, 7, 8, 9, 12, 14, 15])
            inputs = random.sample(range(24, 85), 3)
            p1, p2, p3 = [(x, x - delta) for x in inputs]
            rule_text = f"subtracts {delta} from each number"
        elif rule_type == "double_plus":
            bump = random.choice([1, 2, 3])
            inputs = random.sample(range(6, 26), 3)
            p1, p2, p3 = [(x, x * 2 + bump) for x in inputs]
            rule_text = f"doubles each number, then adds {bump}"
        elif rule_type == "double_minus":
            drop = random.choice([1, 2, 3])
            inputs = random.sample(range(7, 26), 3)
            p1, p2, p3 = [(x, x * 2 - drop) for x in inputs]
            rule_text = f"doubles each number, then subtracts {drop}"
        else:
            inputs = random.sample(range(12, 48), 3)
            inputs = [x * 2 for x in inputs]
            p1, p2, p3 = [(x, x // 2) for x in inputs]
            rule_text = "cuts each number in half"

        ans = p3[1]
        offsets = random.sample([-6, -4, -3, -2, -1, 1, 2, 3, 4, 6], 5)
        options = _make_unique_int_options(ans, offsets)
        correct_letter = "ABCD"[options.index(ans)]
        opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
        puzzle_notation = f"[ {p1[0]}→{p1[1]} ]  [ {p2[0]}→{p2[1]} ]  [ {p3[0]}→? ]"
        item_key = f"rule:{rule_type}:{ans}"
        fallback_q = f"Find the secret rule! {puzzle_notation}"
        fallback_exp = f"The rule {rule_text}."
        instruction = (
            f"Theme: {theme['label']} ({theme['setting']}). "
            f"Frame this exact input-to-output puzzle as {theme['rule_hook']} (do NOT write awkward phrases like 'the forest rule'—name a concrete dial, gauge, cipher, or gadget!). "
            f"You MUST include this exact notation inside 'question': '{puzzle_notation}'. "
            f"Use these exact 4 choices: {opts_str}. "
            f"The correct answer MUST be '{correct_letter}) {ans}' (Rule: it {rule_text})."
        )

    elif mode_idx == 7:
        # Transitive Logic Deduction (3-item ordering with shuffled clues)
        category_tag = "LOGIC TRAIL"
        logic_scenarios = [
            ("nasa", [("Apollo", "Apollo"), ("Orion", "Orion"), ("Artemis", "Artemis")], "launched before", "launched after", "FIRST", "SECOND", "LAST"),
            ("aviation", [("Jet 7", "Jet 7"), ("Glider 3", "Glider 3"), ("Heli 9", "Heli 9")], "flew higher than", "flew lower than", "HIGHEST", "in the MIDDLE", "LOWEST"),
            ("volcanoes", [("Fuji", "Fuji"), ("Etna", "Etna"), ("Kilauea", "Kilauea")], "is taller than", "is shorter than", "TALLEST", "in the MIDDLE", "SHORTEST"),
            ("penguins", [("Pebble", "Pebble"), ("Frost", "Frost"), ("Drift", "Drift")], "waddled faster than", "waddled slower than", "FASTEST", "in the MIDDLE", "SLOWEST"),
            ("public_transit", [("Rockville", "Rockville"), ("Bethesda", "Bethesda"), ("Metro Center", "Metro Center"), ("Union Station", "Union Station"), ("Silver Spring", "Silver Spring")], "comes before", "comes after", "FIRST", "SECOND", "LAST"),
            ("music", [("Violin", "Violin"), ("Horn", "Horn"), ("Drum", "Drum")], "played louder than", "played softer than", "LOUDEST", "in the MIDDLE", "SOFTEST"),
            ("tiny_chef", [("Berry", "Berry"), ("Oat", "Oat"), ("Lime", "Lime")], "baked faster than", "baked slower than", "FASTEST", "in the MIDDLE", "SLOWEST"),
            ("moomin", [("Snufkin", "Snufkin"), ("Moomin", "Moomin"), ("Little My", "Little My")], "walked farther than", "walked less far than", "FARTHEST", "in the MIDDLE", "LEAST"),
            ("marvel", [("Cap", "Cap"), ("Thor", "Thor"), ("Spidey", "Spidey")], "arrived before", "arrived after", "FIRST", "SECOND", "LAST"),
            ("eagle", [("Peak", "Peak"), ("Ridge", "Ridge"), ("Canyon", "Canyon")], "soared higher than", "soared lower than", "HIGHEST", "in the MIDDLE", "LOWEST"),
        ]
        t_id, items, gt_phrase, lt_phrase, top_lbl, mid_lbl, bot_lbl = _choose_fresh(
            logic_scenarios, lambda x: f"logic:{x[0]}", recent_items
        )
        item_key = f"logic:{t_id}"
        theme = _pick_theme([t_id], recent_themes)
        game_mode = random.choice(theme["titles"])
        if t_id == "public_transit":
            # Keep 3 real WMATA Red Line stations in true geographic order (either direction)
            idxs = sorted(random.sample(range(len(items)), 3))
            ranked = [items[i] for i in idxs]
            if random.random() < 0.5:
                ranked.reverse()
        else:
            ranked = items[:]
            random.shuffle(ranked)
        # ranked[0] > ranked[1] > ranked[2]
        top_opt, top_n = ranked[0]
        mid_opt, mid_n = ranked[1]
        bot_opt, bot_n = ranked[2]

        # Build two unambiguous clues in random order & phrasing
        c1 = f"{top_n} {gt_phrase} {mid_n}." if random.random() < 0.5 else f"{mid_n} {lt_phrase} {top_n}."
        c2 = f"{mid_n} {gt_phrase} {bot_n}." if random.random() < 0.5 else f"{bot_n} {lt_phrase} {mid_n}."
        clues = [c1, c2]
        random.shuffle(clues)

        ask_idx = random.choice([0, 1, 2])
        ask_lbl = [top_lbl, mid_lbl, bot_lbl][ask_idx]
        ans = [top_opt, mid_opt, bot_opt][ask_idx]
        options = [top_opt, mid_opt, bot_opt, "It's a tie"]
        random.shuffle(options)
        correct_letter = "ABCD"[options.index(ans)]
        opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
        clue_block = f"{clues[0]} {clues[1]} Which is {ask_lbl}?"
        order_str = f"{top_n} → {mid_n} → {bot_n}"
        fallback_q = clue_block
        fallback_exp = f"Order: {order_str}."
        instruction = (
            f"Theme: {theme['label']} ({theme['setting']}). "
            f"Frame this 2-clue logic deduction inside this theme. "
            f"You MUST include these exact clues and question inside 'question' (keep total <=120 chars): '{clue_block}'. "
            f"Use these exact 4 choices: {opts_str}. "
            f"The correct answer MUST be '{correct_letter}) {ans}' (Order: {order_str})."
        )

    elif mode_idx == 8:
        # Science & World Trivia (interest-tailored Grade 2/3 facts)
        category_tag = "FACT QUEST"
        trivia_pool = [
            # (id, question_core, ans, distractors, explanation, preferred_theme_ids)
            ("apollo11", "Which NASA mission first landed astronauts on the Moon?", "Apollo 11", ["Apollo 7", "Voyager 1", "Gemini 4"], "Apollo 11 landed Neil Armstrong & Buzz Aldrin in 1969!", ["nasa"]),
            ("jupiter_spot", "Which planet has a giant swirling storm called the Great Red Spot?", "Jupiter", ["Mars", "Saturn", "Neptune"], "Jupiter's Great Red Spot is bigger than Earth!", ["space", "nasa"]),
            ("saturn_rings", "Which planet is famous for its wide, bright icy rings?", "Saturn", ["Mercury", "Venus", "Mars"], "Saturn's rings are made of billions of ice chunks!", ["space", "nasa"]),
            ("emperor_egg", "How do Emperor penguin dads keep their egg warm in winter?", "On their feet", ["In a tree", "Under sand", "In a cave"], "Dad balances the egg on his feet under a warm flap!", ["penguins", "werner_herzog"]),
            ("penguins_home", "Where do wild Emperor penguins live?", "Antarctica", ["The Arctic", "The Sahara", "Hawaii"], "Emperor penguins live only on icy Antarctica!", ["penguins"]),
            ("eagle_food", "What is a Bald Eagle's favorite food to snatch from rivers?", "Fish", ["Acorns", "Grass", "Berries"], "Bald Eagles have grippy talons built to catch fish!", ["eagle"]),
            ("eagle_wingspan", "About how wide can a grown Bald Eagle's wingspan reach?", "7 feet", ["2 feet", "15 feet", "1 foot"], "A Bald Eagle's wings stretch about 6 to 7 feet wide!", ["eagle"]),
            ("magma_vs_lava", "What is melted rock called BEFORE it erupts out of a volcano?", "Magma", ["Lava", "Basalt", "Pumice"], "Underground it's magma; once it erupts, it's lava!", ["volcanoes"]),
            ("ring_of_fire", "What is the chain of volcanoes around the Pacific Ocean called?", "Ring of Fire", ["Lava Belt", "Ash Circle", "Magma Road"], "The Ring of Fire holds most of Earth's active volcanoes!", ["volcanoes"]),
            ("plane_lift", "What upward force pushes an airplane's wings into the sky?", "Lift", ["Gravity", "Drag", "Friction"], "Fast air over curved wings creates upward lift!", ["aviation"]),
            ("cockpit_name", "What is the front room where airplane pilots sit and steer?", "Cockpit", ["Galley", "Cargo bay", "Runway"], "Pilots control the plane from the cockpit!", ["aviation"]),
            ("decl_1776", "Which 1776 document declared the 13 colonies independent?", "Declaration", ["Map Book", "Almanac", "Train Pass"], "The Declaration of Independence was signed in 1776!", ["american_revolution"]),
            ("wmata_red", "Which DC Metro line runs through Shady Grove and Rockville?", "Red Line", ["Blue Line", "Green Line", "Silver Line"], "The Red Line connects Shady Grove, Rockville, and DC!", ["public_transit"]),
            ("whole_note", "How many beats does a whole note get in 4/4 music time?", "4 beats", ["1 beat", "2 beats", "8 beats"], "A whole note lasts for all 4 beats of the measure!", ["music"]),
            ("compass_north", "Which direction does a compass needle's red tip always point?", "North", ["South", "East", "West"], "Earth's magnetic field pulls the red tip toward North!", ["outdoors"]),
            ("rosa_parks", "Who refused to give up her bus seat in 1955 for fairness?", "Rosa Parks", ["Betsy Ross", "Amelia Earhart", "Sally Ride"], "Rosa Parks sparked the peaceful Montgomery Bus Boycott!", ["civil_disobedience"]),
            ("yeast_gas", "What gas makes bread dough puff up when yeast is added?", "Carbon dioxide", ["Helium", "Oxygen", "Steam"], "Yeast makes tiny carbon dioxide bubbles in the dough!", ["tiny_chef"]),
            ("mars_nick", "Why is Mars nicknamed the Red Planet?", "Rusty iron dust", ["Red oceans", "Hot lava", "Red clouds"], "Iron-rich dust on Mars rusts and turns it red!", ["nasa", "space"]),
        ]
        tid, q_core, ans, distractors, exp_text, pref_themes = _choose_fresh(
            trivia_pool, lambda x: f"trivia:{x[0]}", recent_items
        )
        item_key = f"trivia:{tid}"
        theme = _pick_theme(pref_themes, recent_themes)
        game_mode = random.choice(theme["titles"])
        options = [ans] + distractors
        random.shuffle(options)
        correct_letter = "ABCD"[options.index(ans)]
        opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
        fallback_q = q_core
        fallback_exp = exp_text
        instruction = (
            f"Theme: {theme['label']} ({theme['setting']}). "
            f"Frame this true science/world trivia question playfully inside this theme (keep total <=120 chars). "
            f"Keep the core question accurate: '{q_core}'. "
            f"Use these exact 4 choices: {opts_str}. "
            f"The correct answer MUST be '{correct_letter}) {ans}' (Fact: {exp_text})."
        )

    elif mode_idx == 9:
        # 3 Truths & a Fib (critical thinking & fact-checking)
        category_tag = "FIB FINDER"
        fib_pool = [
            # (id, topic, truths_3, fib, reason, preferred_theme_ids)
            ("penguins_fly", "penguins", ["Penguins are birds", "They swim very fast", "They live in Antarctica"], "Penguins can fly", "Penguins use flippers to swim, not fly!", ["penguins", "werner_herzog"]),
            ("space_jupiter", "space", ["Mars is the Red Planet", "The Moon orbits Earth", "The Sun is a star"], "Jupiter is solid rock", "Jupiter is a giant gas planet, not solid rock!", ["nasa", "space"]),
            ("volcano_cold", "volcanoes", ["Lava is melted rock", "Ash shoots in the sky", "Some sit underwater"], "Lava is freezing cold", "Lava is super hot—over 1,300 degrees!", ["volcanoes"]),
            ("eagle_bald", "Bald Eagles", ["They have sharp talons", "They build huge nests", "They eat lots of fish"], "They are actually bald", "Bald Eagles have white head feathers, not bald skin!", ["eagle"]),
            ("music_trumpet", "music", ["Violins have strings", "Drums keep the beat", "Pianos have 88 keys"], "Trumpets have strings", "A trumpet is a brass horn—it has no strings!", ["music"]),
            ("rev_planes", "1776 history", ["13 colonies united", "Washington led troops", "Revere rode at night"], "Jets flew in 1776", "Airplanes weren't invented until 1903!", ["american_revolution"]),
            ("camp_sunrise", "the outdoors", ["Compasses point north", "Tents block the rain", "Trees make oxygen"], "The Sun rises in west", "The Sun always rises in the east and sets in the west!", ["outdoors"]),
            ("plane_moon", "airplanes", ["Wings create lift", "Pilots sit in cockpits", "Runways guide takeoffs"], "Planes fly to the Moon", "Planes need air—only rockets reach the Moon!", ["aviation", "nasa"]),
            ("metro_seas", "DC Metro", ["Red Line hits Rockville", "Trains run on tracks", "Metro goes underground"], "Metro trains sail seas", "Metro trains ride steel rails, never the ocean!", ["public_transit"]),
            ("solar_pluto", "our Solar System", ["Earth has one moon", "Saturn has icy rings", "Mercury is near Sun"], "Pluto is the biggest", "Jupiter is biggest; Pluto is a tiny dwarf planet!", ["space", "nasa"]),
            ("cook_sugar", "kitchen science", ["Water boils at 212°F", "Yeast makes dough rise", "Ice melts into water"], "Sugar tastes very sour", "Sugar tastes sweet, while lemons taste sour!", ["tiny_chef"]),
            ("peace_march", "peaceful change", ["Marches can be calm", "Boycotts skip buying", "Petitions share ideas"], "Only adults can help", "Kids can stand up for fairness and kindness too!", ["civil_disobedience"]),
        ]
        fid, topic, truths, fib, reason, pref_themes = _choose_fresh(
            fib_pool, lambda x: f"fib:{x[0]}", recent_items
        )
        item_key = f"fib:{fid}"
        theme = _pick_theme(pref_themes, recent_themes)
        game_mode = random.choice(theme["titles"])
        options = truths + [fib]
        random.shuffle(options)
        correct_letter = "ABCD"[options.index(fib)]
        opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
        ans = fib
        fallback_q = f"3 Truths & a Fib about {topic}! Which statement is the sneaky FIB?"
        fallback_exp = reason
        instruction = (
            f"Theme: {theme['label']} ({theme['setting']}). "
            f"Frame a '3 Truths & a Fib' detective game about {topic}: ask which of the 4 choices is the FIB! "
            f"Do NOT put the choices inside 'question'. "
            f"Use these exact 4 choices: {opts_str}. "
            f"The correct answer MUST be '{correct_letter}) {fib}' ({reason})."
        )

    elif mode_idx == 10:
        # Clock, Coins & Equal Shares (MCPS Units 6-7 Real-World Math)
        category_tag = "CLOCK & COIN"
        sub_kind = random.choice(["coins", "time", "fractions"])
        if sub_kind == "coins":
            theme = _pick_theme(["public_transit", "tiny_chef", "moomin", "disney"], recent_themes)
            game_mode = random.choice(theme["titles"])
            q_cnt = random.randint(1, 3)
            d_cnt = random.randint(1, 4)
            n_cnt = random.randint(1, 3)
            total_c = q_cnt * 25 + d_cnt * 10 + n_cnt * 5
            ans_str = f"{total_c}¢"
            offsets = random.sample([-15, -10, -5, 5, 10, 15, 20], 4)
            raw_ints = _make_unique_int_options(total_c, offsets)
            options = [f"{x}¢" for x in raw_ints]
            correct_letter = "ABCD"[options.index(ans_str)]
            opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
            ans = ans_str
            q_label = "quarter" if q_cnt == 1 else "quarters"
            d_label = "dime" if d_cnt == 1 else "dimes"
            n_label = "nickel" if n_cnt == 1 else "nickels"
            puzzle_notation = f"{q_cnt} {q_label} + {d_cnt} {d_label} + {n_cnt} {n_label} = [ ? ]"
            item_key = f"coins:{q_cnt}:{d_cnt}:{n_cnt}"
            fallback_q = f"Count the coins! {puzzle_notation}"
            fallback_exp = f"{q_cnt * 25}¢ + {d_cnt * 10}¢ + {n_cnt * 5}¢ = {total_c}¢!"
            instruction = (
                f"Theme: {theme['label']} ({theme['setting']}). "
                f"Frame this coin-counting challenge inside this theme. "
                f"You MUST include this exact coin sum inside 'question': '{puzzle_notation}'. "
                f"Use these exact 4 choices: {opts_str}. "
                f"The correct answer MUST be '{correct_letter}) {ans_str}' ({fallback_exp})."
            )
        elif sub_kind == "time":
            theme = _pick_theme(["nasa", "aviation", "public_transit", "tiny_chef"], recent_themes)
            game_mode = random.choice(theme["titles"])
            start_h = random.randint(1, 10)
            start_m = random.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50])
            add_m = random.choice([15, 20, 25, 30, 35, 40, 45])
            total_m = start_h * 60 + start_m + add_m
            end_h = (total_m // 60 - 1) % 12 + 1
            end_m = total_m % 60
            start_str = f"{start_h}:{start_m:02d}"
            ans_str = f"{end_h}:{end_m:02d}"
            cand_mins = [total_m]
            for delta in random.sample([-15, -10, -5, 5, 10, 15, 20], 6):
                c_m = total_m + delta
                if c_m > 0 and c_m not in cand_mins:
                    cand_mins.append(c_m)
                if len(cand_mins) == 4:
                    break
            random.shuffle(cand_mins)
            options = [f"{(m // 60 - 1) % 12 + 1}:{m % 60:02d}" for m in cand_mins]
            correct_letter = "ABCD"[options.index(ans_str)]
            opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
            ans = ans_str
            puzzle_notation = f"{start_str} + {add_m} min = [ ? ]"
            item_key = f"time:{start_str}:{add_m}"
            fallback_q = f"Check the mission clock! {puzzle_notation}"
            fallback_exp = f"Adding {add_m} minutes to {start_str} lands at {ans_str}!"
            instruction = (
                f"Theme: {theme['label']} ({theme['setting']}). "
                f"Frame this elapsed-time clock challenge inside this theme. "
                f"You MUST include this exact time expression inside 'question': '{puzzle_notation}'. "
                f"Use these exact 4 choices: {opts_str}. "
                f"The correct answer MUST be '{correct_letter}) {ans_str}' ({fallback_exp})."
            )
        else:
            theme = _pick_theme(["tiny_chef", "moomin", "penguins", "outdoors"], recent_themes)
            game_mode = random.choice(theme["titles"])
            parts, part_word = random.choice([(2, "half"), (3, "third"), (4, "fourth")])
            each_share = random.randint(3, 12)
            total_items = parts * each_share
            ans_val = each_share
            offsets = random.sample([-4, -3, -2, -1, 1, 2, 3, 4, 5], 5)
            options = [str(x) for x in _make_unique_int_options(ans_val, offsets)]
            correct_letter = "ABCD"[options.index(str(ans_val))]
            opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
            ans = str(ans_val)
            puzzle_notation = f"1 {part_word} of {total_items} = [ ? ]"
            item_key = f"frac:{parts}:{total_items}"
            fallback_q = f"Share equally! {puzzle_notation}"
            fallback_exp = f"{total_items} split into {parts} equal groups is {ans_val} each!"
            instruction = (
                f"Theme: {theme['label']} ({theme['setting']}). "
                f"Frame this equal-shares fraction puzzle inside this theme. "
                f"You MUST include this exact fraction prompt inside 'question': '{puzzle_notation}'. "
                f"Use these exact 4 choices: {opts_str}. "
                f"The correct answer MUST be '{correct_letter}) {ans}' ({fallback_exp})."
            )

    else:
        # Mode 11: Lateral-Thinking Riddles
        category_tag = "RIDDLE VAULT"
        riddle_pool = [
            # (id, riddle_text, ans, distractors, explanation, preferred_theme_ids)
            ("clock", "What has hands and a face, yet can never clap or smile?", "A clock", ["A robot", "A glove", "A mirror"], "A clock has hour/minute hands and a numbered face!", ["nasa", "public_transit"]),
            ("hole", "The more you take away from me, the bigger I get. What am I?", "A hole", ["A mountain", "A balloon", "A shadow"], "Digging more dirt out makes a hole bigger!", ["outdoors", "volcanoes"]),
            ("stamp", "What travels all around the world while staying in one corner?", "A stamp", ["A compass", "A satellite", "A suitcase"], "A postage stamp sits in the corner of an envelope!", ["american_revolution", "aviation"]),
            ("map", "What has cities, rivers, and peaks, yet no houses, water, or trees?", "A map", ["A trail", "A compass", "A tent"], "A map draws cities and rivers on flat paper!", ["outdoors", "public_transit"]),
            ("towel", "What gets wetter and wetter the more it dries?", "A towel", ["A sponge", "A cloud", "A raincoat"], "A towel absorbs water as it dries you off!", ["penguins", "tiny_chef"]),
            ("bottle", "What has a neck without a head and wears a cap?", "A bottle", ["A turtle", "A jacket", "A guitar"], "A bottle has a narrow neck and a bottle cap!", ["tiny_chef", "outdoors"]),
            ("name", "What belongs to you, yet other people use it more than you do?", "Your name", ["Your shoes", "Your bike", "Your hat"], "Friends say your name way more often than you do!", ["moomin", "disney"]),
            ("piano", "What has 88 keys, yet cannot open a single locked door?", "A piano", ["A janitor", "A castle", "A vault"], "A piano has 88 musical keys instead of door keys!", ["music"]),
            ("river", "What runs all day without legs and has a mouth that never talks?", "A river", ["A train", "A clock", "A breeze"], "A river flows continuously to its river mouth!", ["eagle", "outdoors"]),
            ("shadow", "I follow you everywhere in sunlight, yet vanish in the dark. What am I?", "Your shadow", ["A penguin", "A cloud", "A footprint"], "Your shadow only appears when light is blocked!", ["space", "moomin"]),
            ("needle", "What has a single eye, yet still cannot see a thing?", "A needle", ["A telescope", "A button", "A lantern"], "Thread goes through the tiny 'eye' of a needle!", ["tiny_chef", "disney"]),
            ("keyboard", "What has keys with no locks and a space with no room?", "A keyboard", ["A map", "A padlock", "A backpack"], "A keyboard has letter keys and a Space bar!", ["nasa", "marvel"]),
        ]
        rid, riddle_q, ans, distractors, exp_text, pref_themes = _choose_fresh(
            riddle_pool, lambda x: f"riddle:{x[0]}", recent_items
        )
        item_key = f"riddle:{rid}"
        theme = _pick_theme(pref_themes, recent_themes)
        game_mode = random.choice(theme["titles"])
        options = [ans] + distractors
        random.shuffle(options)
        correct_letter = "ABCD"[options.index(ans)]
        opts_str = ", ".join(f"{'ABCD'[i]}={options[i]}" for i in range(4))
        fallback_q = riddle_q
        fallback_exp = exp_text
        instruction = (
            f"Theme: {theme['label']} ({theme['setting']}). "
            f"Present this clever riddle inside this theme (keep total <=120 chars). "
            f"Keep the exact riddle meaning intact: '{riddle_q}'. "
            f"Use these exact 4 choices: {opts_str}. "
            f"The correct answer MUST be '{correct_letter}) {ans}' ({exp_text})."
        )

    fallback_payload = {
        "game_mode": game_mode,
        "category_tag": category_tag,
        "question": fallback_q,
        "choice_a": str(options[0]),
        "choice_b": str(options[1]),
        "choice_c": str(options[2]),
        "choice_d": str(options[3]),
        "answer": f"{correct_letter}) {ans}",
        "explanation": fallback_exp,
    }
    return mode_idx, game_mode, category_tag, instruction, theme, item_key, fallback_payload

def clean_choice_text(val):
    text = str(val).strip()
    return re.sub(r"^[A-Da-d][\)\.\:]\s*", "", text).strip()

def get_kid_calendar_context(today_obj):
    today_str = today_obj.isoformat()

    if today_str in MCPS_HOLIDAYS:
        day_badge = MCPS_HOLIDAYS[today_str]
        quest_banner = "HOLIDAY BONUS QUEST"
    elif today_obj.weekday() >= 5:
        day_badge = "Weekend Quest Mode!"
        quest_banner = "WEEKEND ADVENTURE"
    elif today_str in MCPS_SPECIAL_DAYS:
        day_badge = MCPS_SPECIAL_DAYS[today_str]
        quest_banner = "HALF-DAY POWER QUEST"
    else:
        day_badge = f"Happy {today_obj.strftime('%A')}! School Day Quest"
        quest_banner = "DAILY BRAIN QUEST"

    unit_standards = "2-digit addition/subtraction within 100, place value, and missing numbers."
    for start_s, end_s, u_standards in PACING_CALENDAR:
        if start_s <= today_str <= end_s:
            unit_standards = u_standards
            break

    return day_badge, quest_banner, unit_standards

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
                    "game_mode": {"type": "STRING"},
                    "category_tag": {"type": "STRING"},
                    "question": {"type": "STRING"},
                    "choice_a": {"type": "STRING"},
                    "choice_b": {"type": "STRING"},
                    "choice_c": {"type": "STRING"},
                    "choice_d": {"type": "STRING"},
                    "answer": {"type": "STRING"},
                    "explanation": {"type": "STRING"},
                },
                "required": [
                    "game_mode", "category_tag", "question",
                    "choice_a", "choice_b", "choice_c", "choice_d",
                    "answer", "explanation",
                ],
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

def _strip_emojis(s):
    cleaned = "".join(ch for ch in str(s) if ord(ch) < 0x1F000 and ord(ch) not in (0x200D, 0xFE0F))
    return re.sub(r"  +", " ", cleaned).strip()

def finalize_quest_payload(quest_data, day_badge, quest_banner, game_mode):
    quest_data["question"] = _strip_emojis(quest_data["question"].replace("*", "×").replace("/", "÷").replace("\n", " "))
    quest_data["game_mode"] = _strip_emojis(quest_data.get("game_mode", game_mode))
    quest_data["answer"] = _strip_emojis(quest_data.get("answer", ""))
    quest_data["explanation"] = _strip_emojis(quest_data.get("explanation", ""))
    for key in ("choice_a", "choice_b", "choice_c", "choice_d"):
        quest_data[key] = _strip_emojis(clean_choice_text(quest_data.get(key, "")))

    quest_data["choices"] = " | ".join([
        quest_data["choice_a"],
        quest_data["choice_b"],
        quest_data["choice_c"],
        quest_data["choice_d"],
    ])
    quest_data["day_badge"] = day_badge
    quest_data["quest_banner"] = quest_banner
    quest_data.pop("model_used", None)
    quest_data["updated_at"] = datetime.now().strftime("%B %d, %I:%M %p")
    return quest_data


def save_quest_output(quest_data, day_badge, quest_banner, game_mode, use_kids, model_label,
                      dry_run=False, history=None, mode_idx=None, theme_id=None, item_key=None):
    quest_data = finalize_quest_payload(quest_data, day_badge, quest_banner, game_mode)
    if dry_run:
        print(json.dumps(quest_data, indent=2, ensure_ascii=False))
        return

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    temp_file = OUTPUT_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(quest_data, f, indent=2, ensure_ascii=False)
    os.replace(temp_file, OUTPUT_FILE)
    os.chmod(OUTPUT_FILE, 0o666)

    if history is not None:
        if mode_idx is not None:
            history.setdefault("modes", []).append(mode_idx)
        if theme_id:
            history.setdefault("themes", []).append(theme_id)
        if item_key:
            history.setdefault("items", []).append(item_key)
        save_history(history)

    cast_tag = f"{KID_1_NAME} & {KID_2_NAME}" if use_kids else "General"
    print(f"[{datetime.now()}] Generated ({model_label} | {game_mode} | {cast_tag}): {quest_data['question']}")


def parse_args():
    parser = argparse.ArgumentParser(description="Generate daily Brain Quest JSON for TRMNL / LaraPaper.")
    parser.add_argument("--mode", type=int, choices=range(NUM_MODES), default=None,
                        help=f"Force a specific puzzle mode (0..{NUM_MODES - 1}).")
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

    today_obj = date.today()
    history = load_history()
    day_badge, quest_banner, unit_standards = get_kid_calendar_context(today_obj)
    mode_idx, game_mode, category_tag, mode_instruction, theme, item_key, fallback_payload = build_quest_blueprint(
        forced_mode=args.mode, history=history
    )

    # 70% probability of featuring the configured kids as main characters
    use_kids = random.random() < 0.70

    if args.no_llm:
        save_quest_output(
            fallback_payload, day_badge, quest_banner, game_mode, use_kids, "local/no-llm",
            dry_run=args.dry_run, history=history, mode_idx=mode_idx, theme_id=theme["id"], item_key=item_key
        )
        return

    if use_kids:
        character_rule = (
            f"CHARACTER REQUIREMENT: Feature BOTH '{KID_1_NAME}' and '{KID_2_NAME}' as the heroes in 'question' "
            f"(e.g., '{KID_1_NAME} and {KID_2_NAME} ...') while {theme['setting']}."
        )
    else:
        character_rule = (
            f"CHARACTER REQUIREMENT: Do NOT use the names {KID_1_NAME} or {KID_2_NAME} in this quest. "
            f"Feature {theme['narrator']} instead."
        )

    system_prompt = (
        "You are a playful children's puzzle designer creating fun daily brain quests for an advanced Grade 2 reader and math thinker "
        "(late Grade 2 / early Grade 3 level, Tier-2 vocabulary) on an 800x480 monochrome e-ink screen. "
        "NEVER use academic or test-prep words like 'CogAT', 'DIBELS', 'mCLASS', 'Quantitative', 'Verbal', 'Nonverbal', 'Assessment', or 'Test' anywhere in your output. "
        "Output ONLY valid JSON with these exact keys:\n"
        '{"game_mode": "STRING", "category_tag": "STRING", "question": "STRING", '
        '"choice_a": "STRING", "choice_b": "STRING", "choice_c": "STRING", "choice_d": "STRING", '
        '"answer": "STRING", "explanation": "STRING"}\n'
        "Rules:\n"
        f"- 'game_mode': '{game_mode}'\n"
        f"- 'category_tag': '{category_tag}'\n"
        f"- {character_rule}\n"
        "- 'question': Exciting, crisp 1–2 sentence mini-quest (max 120 characters) that preserves the exact symbolic pattern/notation, blanked sentence, or logic clues from the blueprint (e.g., 'A : B :: C : [ ? ]', '14, 19, 24, 29, [ ? ]', '[ 15 + 8 ] = [ 20 + ? ]', '[ 12→19 ]', or '[ ___ ]'). Do NOT put the answer or choices inside 'question'. Convert * or / to × or ÷.\n"
        "- 'choice_a' through 'choice_d': Short, distinct options (max 22 characters each). Do NOT prefix choices with 'A)', 'B)', 'C)', 'D)'.\n"
        "- 'answer': Format as 'B) <exact winning choice text>'.\n"
        "- 'explanation': 1 cheerful, sharp sentence explaining the secret trick or rule (max 75 characters).\n"
        "- Never output color Unicode emojis; use plain text or BMP monochrome shapes (■ □ ▲ △ ● ○ ◆ ◇ ★ ☆) only."
    )

    user_prompt = (
        f"Today is {today_obj.strftime('%A, %B %d')} ({day_badge}). "
        f"Quest blueprint: {mode_instruction}"
    )

    # 1. Primary: Gemini API (auto-discover active models for this key)
    if GEMINI_API_KEY:
        try:
            gemini_models = get_available_gemini_models() or GEMINI_FALLBACK_MODELS
        except Exception as e:
            print(f"Gemini model discovery error: {e}", file=sys.stderr)
            gemini_models = GEMINI_FALLBACK_MODELS

        for model_id in gemini_models:
            try:
                quest_data = call_gemini(model_id, system_prompt, user_prompt)
                save_quest_output(
                    quest_data, day_badge, quest_banner, game_mode, use_kids, f"gemini/{model_id}",
                    dry_run=args.dry_run, history=history, mode_idx=mode_idx, theme_id=theme["id"], item_key=item_key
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
                quest_data = call_groq(model_id, system_prompt, user_prompt)
                save_quest_output(
                    quest_data, day_badge, quest_banner, game_mode, use_kids, f"groq/{model_id}",
                    dry_run=args.dry_run, history=history, mode_idx=mode_idx, theme_id=theme["id"], item_key=item_key
                )
                return
            except Exception as e:
                print(f"Skipping groq/{model_id}: {e}", file=sys.stderr)
                continue

    # 3. Last-resort deterministic fallback so the e-ink screen stays fresh
    print("All LLM providers failed; using deterministic local fallback.", file=sys.stderr)
    save_quest_output(
        fallback_payload, day_badge, quest_banner, game_mode, use_kids, "local/fallback",
        dry_run=args.dry_run, history=history, mode_idx=mode_idx, theme_id=theme["id"], item_key=item_key
    )

if __name__ == "__main__":
    main()
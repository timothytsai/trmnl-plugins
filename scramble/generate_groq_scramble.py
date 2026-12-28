#!/usr/bin/env python3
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
if not GEMINI_API_KEY and not GROQ_API_KEY:
    print("Error: GEMINI_API_KEY or GROQ_API_KEY not found in .env or environment.", file=sys.stderr)
    sys.exit(1)

DATA_DIR = load_env_var(("DATA_DIR",)) or "/volume1/docker/trmnl/data"
OUTPUT_FILE = os.path.join(DATA_DIR, "groq_scramble.json")
HISTORY_FILE = os.path.join(DATA_DIR, "groq_scramble_history.json")
HISTORY_MAX = 150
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

# MCPS Grade 2 CKLA / ELA Pacing Schedule (2026-2027)
MCPS_VOCAB_PACING = [
    ("2026-08-24", "2026-09-25", "UNIT 1: FAIRY TALES & TALL TALES",
     "Folktales, exaggeration, forest adventures, cleverness, and classic story vocabulary."),
    ("2026-09-26", "2026-10-30", "UNIT 2: EARLY ASIAN CIVILIZATIONS",
     "Ancient rivers, farming, festivals, silk, inventions, mountains, and traditions."),
    ("2026-10-31", "2026-12-04", "UNIT 3: ANCIENT GREEK CIVILIZATION & MYTHS",
     "Olympics, architecture, heroes, labyrinths, wisdom, quests, and mythology."),
    ("2026-12-05", "2027-01-22", "UNIT 4: HISTORY & CITIZENSHIP",
     "Symbols, freedom, harbors, bravery, treaties, exploration, and community."),
    ("2027-01-23", "2027-02-26", "UNIT 5: CYCLES IN NATURE",
     "Seasons, rotation, germination, metamorphosis, evaporation, and habitats."),
    ("2027-02-27", "2027-04-09", "UNIT 6: WESTWARD EXPANSION",
     "Pioneers, wagons, prairies, canals, steamboats, frontiers, and journeys."),
    ("2027-04-10", "2027-05-14", "UNIT 7: INSECTS & POLLINATION",
     "Antennae, thorax, colonies, nectar, camouflage, hives, and life cycles."),
    ("2027-05-15", "2027-06-18", "UNIT 8: HUMAN BODY & NUTRITION",
     "Digestion, nutrients, muscles, skeleton, energy, hydration, and healthy habits.")
]

SKIP_KEYWORDS = (
    "whisper", "guard", "tts", "audio", "embedding",
    "vision", "orpheus", "playai", "allam", "compound", "prompt-guard"
)

def get_current_domain(today_str):
    for start_d, end_d, unit_title, domain_desc in MCPS_VOCAB_PACING:
        if start_d <= today_str <= end_d:
            return unit_title, domain_desc
    return ("GRADE 2 CORE VOCABULARY", "Everyday Grade 2 Tier-2 words from science, reading, and social studies.")

def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [w for w in data if isinstance(w, str)]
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

def scramble_word(word):
    letters = list(word.upper().strip())
    if len(letters) <= 1:
        return " ".join(letters)
    scrambled_list = letters[:]
    for _ in range(15):
        random.shuffle(scrambled_list)
        if scrambled_list != letters:
            break
    # Non-breaking spaces keep letters cleanly separated on e-ink
    return "\u00A0".join(scrambled_list)

def mask_target_word(sentence, word):
    # Replace case-insensitive variations cleanly without regex issues
    result = sentence
    for variant in {word.lower(), word.capitalize(), word.upper(), word}:
        result = result.replace(variant, "_____")
    return result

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
        methods = m.get("supportedGenerationMethods", [])
        if "generateContent" not in methods:
            continue
        raw_name = m.get("name", "")
        model_id = raw_name[7:] if raw_name.startswith("models/") else raw_name
        low = model_id.lower()
        if not low.startswith("gemini-"):
            continue
        if any(k in low for k in GEMINI_SKIP_KEYWORDS):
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
            "temperature": 1.0,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "word": {"type": "STRING"},
                    "part_of_speech": {"type": "STRING"},
                    "definition": {"type": "STRING"},
                    "example": {"type": "STRING"},
                },
                "required": ["word", "part_of_speech", "definition", "example"],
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
        "temperature": 1.0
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

def save_vocab_if_valid(vocab, used, history, unit_title, difficulty_label, is_advanced, model_label):
    clean_word = "".join(ch for ch in vocab["word"].upper() if ch.isalpha())
    if len(clean_word) < 4:
        return False
    if clean_word in used:
        print(f"Skipping {model_label}: repeated word {clean_word}", file=sys.stderr)
        return False

    out_data = {
        "word": clean_word,
        "scrambled": scramble_word(clean_word),
        "word_len": len(clean_word),
        "part_of_speech": vocab.get("part_of_speech", "").lower(),
        "definition": vocab.get("definition", ""),
        "example": mask_target_word(vocab.get("example", ""), clean_word),
        "unit": unit_title,
        "difficulty": difficulty_label,
        "is_advanced": is_advanced,
        "updated_at": datetime.now().strftime("%B %d, %I:%M %p")
    }

    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    temp_file = OUTPUT_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(out_data, f, indent=2, ensure_ascii=False)
    os.replace(temp_file, OUTPUT_FILE)
    os.chmod(OUTPUT_FILE, 0o666)
    history.append(clean_word)
    save_history(history)
    print(f"[{datetime.now()}] Generated ({model_label} | {difficulty_label} | {unit_title}): {clean_word}")
    return True

def main():
    today_str = date.today().isoformat()
    unit_title, domain_desc = get_current_domain(today_str)

    # Calibrated for advanced Grade 2 reading level:
    # 55% Grade 3–4 academic Tier-2 stretch words; 45% late Grade 2 / early Grade 3 Tier-2 words
    is_advanced = random.random() < 0.55

    if is_advanced:
        difficulty_label = "CHALLENGE WORD (+1 LEVEL)"
        difficulty_rule = (
            "DIFFICULTY LEVEL: Select an academic Grade 3–4 Tier-2 stretch vocabulary word "
            "(7 to 10 letters, single alphabetic word, no spaces or hyphens) related to the unit theme. "
            "Prefer multisyllabic words or words with common affixes (un-, re-, pre-, -ful, -less, -tion). "
            "Keep the definition and example clear enough for an advanced 2nd grader to deduce."
        )
    else:
        difficulty_label = "MCPS GRADE 2+"
        difficulty_rule = (
            "DIFFICULTY LEVEL: Select a rich late Grade 2 / early Grade 3 Tier-2 vocabulary word "
            "(6 to 8 letters, single alphabetic word, no spaces or hyphens) aligned with the current unit theme. "
            "Prefer multisyllabic words over simple 1-syllable concrete nouns."
        )

    system_prompt = (
        "You are an MCPS (Montgomery County Public Schools) Grade 2–3 literacy and vocabulary specialist. "
        "Generate 1 vocabulary word puzzle for an advanced Grade 2 reader (late Grade 2 / mid Grade 3 reading level). "
        "Output ONLY valid JSON with these exact keys:\n"
        '{"word": "STRING", "part_of_speech": "STRING", "definition": "STRING", "example": "STRING"}\n'
        "Rules:\n"
        f"- {difficulty_rule}\n"
        "- 'word': Uppercase single English word (letters A-Z only, 6–10 letters).\n"
        "- 'part_of_speech': e.g., 'noun', 'verb', or 'adjective'.\n"
        "- 'definition': Kid-friendly 1-sentence definition (max 85 characters).\n"
        "- 'example': A crisp 1-sentence inferential context clue (using cause or contrast, not a synonym giveaway) with the exact target word (max 95 characters)."
    )

    # Variety: avoid recently used words and steer toward a random sub-topic each run
    history = load_history()
    used = set(history)
    subtopics = [s.strip(" .") for s in domain_desc.replace(" and ", ", ").split(",") if s.strip(" .")]
    focus = random.choice(subtopics) if subtopics else domain_desc
    start_letter = random.choice("ABCDEFGHIJKLMNOPRSTUW")
    avoid_list = ", ".join(history[-60:]) or "none"
    user_prompt = (
        f"Date: {today_str}. Run ID: {random.randint(1000, 999999)}. "
        f"Current MCPS Unit: {unit_title} ({domain_desc}).\n"
        f"Focus this word on the sub-topic: '{focus}'.\n"
        f"Prefer (but do not force) a word starting with the letter '{start_letter}'.\n"
        f"Do NOT use any of these recently used words: {avoid_list}."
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
                vocab = call_gemini(model_id, system_prompt, user_prompt)
                if save_vocab_if_valid(vocab, used, history, unit_title, difficulty_label, is_advanced, f"gemini/{model_id}"):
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
                vocab = call_groq(model_id, system_prompt, user_prompt)
                if save_vocab_if_valid(vocab, used, history, unit_title, difficulty_label, is_advanced, f"groq/{model_id}"):
                    return
            except Exception as e:
                print(f"Skipping groq/{model_id}: {e}", file=sys.stderr)
                continue

    sys.exit(1)

if __name__ == "__main__":
    main()
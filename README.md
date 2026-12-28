# TRMNL / LaraPaper Custom Plugins

Custom 800×480 monochrome e-ink plugins, Blade/Liquid templates, and Python JSON generators for [TRMNL](https://usetrmnl.com/) / LaraPaper (running on a Synology NAS sidecar).

## Repository Structure

| Folder / File | Description |
| --- | --- |
| `brain_quest/generate_brain_quest.py`<br>`brain_quest/brain_quest.blade.php` | Daily themed Grade 2/3 enrichment quests (logic, analogies, sequences, equations, shape transforms, science/world trivia, 3 truths & a fib, clock/coin/fraction puzzles, and riddles) with repeat-prevention history and an upside-down answer strip. Supports `--mode 0..11`, `--dry-run`, and `--no-llm`. |
| `little_quest/generate_little_quest.py`<br>`little_quest/little_quest.blade.php` | Pre-K (4yo) visual puzzles (I Spy & Count, Pattern Train, Odd One Out, Picture Math, Sound & Rhyme, Guess Who I Am) with big-sibling co-op tips. Supports `--mode 0..5`, `--dry-run`, and `--no-llm`. |
| `motd/generate_groq_math.py`<br>`motd/groq_math.blade.php` | Daily Grade 2/3 math problems aligned to MCPS pacing (word problems, missing addends, regrouping, mental math, arrays/sharing, measurement, money/time, geometry/fractions) with repeat-prevention history. Supports `--mode 0..9`, `--date YYYY-MM-DD`, `--dry-run`, and `--no-llm`. |
| `scramble/generate_groq_scramble.py`<br>`scramble/groq_scramble.blade.php` | Daily vocabulary word scramble with definition, context clue, and repeat-prevention history. |
| `weather/weather_gburg.blade.php` | 24-hour weather timeline with sunrise/sunset times powered by the Met.no Locationforecast API. |
| `weather/weather_cal.liquid` | Combined weather + today/tomorrow calendar view (Met.no + Google Apps Script). |
| `weather/sunrise_sunset.liquid` | Sunrise and sunset times display. |
| `sleep/goodnight_prep.blade.php` | Overnight sleep screen previewing tomorrow's weather, morning gear cue, school day status, and schedule. |
| `prettyg/prettyg.liquid` | Family calendar showing the upcoming week and next 30 days. |
| `code.gs` | Google Apps Script web app that serves Google Calendar events as compact JSON for polling. |
| `wotd/wotd.liquid` | Merriam-Webster Word of the Day with pronunciation, definition, examples, and origin note. |

## Workflow Architecture

```mermaid
flowchart LR
    subgraph EXT["External APIs & Feeds"]
        GEMINI["Google Gemini API (Primary LLM)"]
        GROQ["Groq API (Fallback LLM)"]
        MET["Met.no Locationforecast 2.0 API"]
        GCAL["Google Calendar + Apps Script (code.gs)"]
        MW["Merriam-Webster WOTD Feed"]
    end

    subgraph NAS["Synology NAS / Sidecar Host"]
        ENV[".env (API Keys, Names, DATA_DIR)"]
        CRON["Cron / Synology Task Scheduler"]
        PY["Python 3 Generators (brain_quest, little_quest, motd, scramble)"]
        JSON["Atomic JSON Payloads + History ($DATA_DIR/*.json)"]
        CRON --> PY
        ENV -.-> PY
        PY -->|"1. Primary"| GEMINI
        PY -->|"2. Fallback"| GROQ
        PY -->|"3. Offline Fallback & Atomic Write"| JSON
    end

    subgraph SERVER["LaraPaper Server (Docker)"]
        POLL["Polling Plugins"]
        TPL["Blade & Liquid Templates (800x480 1-bit E-Ink)"]
        JSON --> POLL
        MET --> POLL
        GCAL --> POLL
        MW --> POLL
        POLL --> TPL
    end

    TRMNL["TRMNL E-Ink Display (Daytime Playlist + Overnight Sleep Screen)"]
    TPL -->|"Rendered 1-bit Monochrome Image"| TRMNL
```

## Dependencies

| Layer | Dependency | Used By | Notes |
| --- | --- | --- | --- |
| **Python Runtime** | Python 3.8+ (standard library only) | `brain_quest`, `little_quest`, `motd`, `scramble` | Zero `pip` packages required (`argparse`, `datetime`, `json`, `os`, `random`, `re`, `sys`, `urllib`). |
| **LLM Providers** | Google Gemini API (`GEMINI_API_KEY`) and/or Groq API (`GROQ_API_KEY`) | `brain_quest`, `little_quest`, `motd`, `scramble` | Gemini is tried first with automatic model discovery; Groq is used as fallback. `brain_quest`, `little_quest`, and `motd` also include a deterministic offline fallback (`--no-llm`). |
| **Server & Renderer** | LaraPaper (Laravel Blade + Liquid + Carbon + headless browser) | All `.blade.php` and `.liquid` templates | Requires `DejaVu Sans` / `Noto Sans` fonts installed in the renderer container for crisp math/arrow/shape glyphs. |
| **Weather Data** | [Met.no Locationforecast 2.0 API](https://api.met.no/) | `weather_gburg.blade.php`, `weather_cal.liquid`, `goodnight_prep.blade.php` | Free, no API key required; set your `lat` and `lon` in the plugin polling URL. |
| **Calendar Bridge** | Google Calendar + Google Apps Script (`code.gs`) | `prettyg.liquid`, `weather_cal.liquid`, `goodnight_prep.blade.php` | Deployed as a Google Apps Script Web App (`/exec` URL). |
| **Dictionary Feed** | Merriam-Webster Word of the Day RSS/JSON feed | `wotd.liquid` | No API key required; polled directly by LaraPaper. |
| **Scheduler & Storage** | Cron / Synology Task Scheduler + shared `$DATA_DIR` | Python generators & LaraPaper | Default `$DATA_DIR` is `/volume1/docker/trmnl/data`, readable by LaraPaper and writable by the scheduler. |

## Setup

### 1. Environment Variables

Copy `.env.example` to `.env` and add at least one API key:

```bash
cp .env.example .env
```

```dotenv
# Primary LLM provider (tried first)
GEMINI_API_KEY=your_gemini_api_key_here

# Fallback LLM provider (used if Gemini is unavailable or unset)
GROQ_API_KEY=your_groq_api_key_here

# Optional personalization for kid-facing quests (defaults to Alex & Sam)
KID_1_NAME=Alex
KID_2_NAME=Sam

# Optional output directory for generated JSON & history files
DATA_DIR=/volume1/docker/trmnl/data
```

Each Python generator checks for `.env` in:
1. The script's own directory
2. The repository root
3. `/volume1/docker/trmnl/.env`
4. Standard environment variables (`GEMINI_API_KEY` / `GOOGLE_API_KEY`, `GROQ_API_KEY` / `API_KEY`)

### 2. Running the Python Generators

All scripts use only the Python 3 standard library (no third-party packages required):

```bash
python3 brain_quest/generate_brain_quest.py
python3 little_quest/generate_little_quest.py
python3 motd/generate_groq_math.py
python3 scramble/generate_groq_scramble.py
```

By default, scripts write JSON payloads atomically to `$DATA_DIR/*.json` (defaulting to `/volume1/docker/trmnl/data/*.json`). Schedule them via cron or Synology Task Scheduler, then point your LaraPaper polling plugins at the generated JSON files.

### 3. Google Calendar Bridge (`code.gs`)

1. Create a new project at [script.google.com](https://script.google.com/) and paste `code.gs`.
2. Replace `XXXXXXXXXXXXXXXX@group.calendar.google.com` with your Google Calendar ID.
3. Deploy as a **Web app** and use the resulting `/exec` URL as the calendar polling endpoint in `prettyg.liquid`, `weather_cal.liquid`, and `goodnight_prep.blade.php`.

"""
posting.py
----------
Base script for Agentic 2x0 - Two Minds, One Voice

This script:
  1. Loads your API key from the .env file
  2. Reads job briefs from jobs.txt
  3. Sends each brief to the AI with your combined prompts
  4. Injects the results into index.html as job postings

Unlike profile.py from the previous project, this script has THREE sections
to fill in: a system prompt, a style reference, and a user prompt.

Your only task: fill in those three sections below.
Do not modify anything else unless you know what you are doing.

Usage:
    python3 posting.py
"""

import html as html_lib
import os
import re
import sys
import time

import json
import urllib.request
import urllib.error


# ============================================================
# Configuration
# ============================================================

GROQ_URL   = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-120b"
TEMPERATURE    = 0.5   # Balanced: consistent structure, some creative flexibility
MAX_TOKENS     = 1000

SCRIPT_DIR            = os.path.dirname(os.path.abspath(__file__))
HTML_OUTPUT_FILE      = os.path.join(SCRIPT_DIR, "index.html")
HTML_JOBS_PLACEHOLDER = "<!-- JOB_POSTINGS -->"
JOBS_FILE             = os.path.join(SCRIPT_DIR, "jobs.txt")
JOB_SEPARATOR         = "---"

HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Job Postings</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>

    <header class="site-header">
        <div class="header-inner">
            <p class="publication-label">Communications</p>
            <h1 class="publication-name">We're Hiring</h1>
            <p class="publication-tagline">Come build something worth building.</p>
        </div>
    </header>

    <main class="container">
        <div class="postings-list">
            <!-- JOB_POSTINGS -->
        </div>
    </main>

    <footer class="site-footer">
        <p>Agentic 2x0 &mdash; Two Minds, One Voice &mdash; Discovery Piscine AI</p>
    </footer>

</body>
</html>
"""


# ============================================================
# Load .env
# ============================================================

def load_env() -> None:
    """Load key=value pairs from .env into os.environ."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)
    candidates = [
        os.path.join(script_dir, ".env"),
        os.path.join(parent_dir, ".env"),
    ]

    filepath = None
    for candidate in candidates:
        if os.path.exists(candidate):
            filepath = candidate
            break

    if filepath is None:
        print()
        print("  [ERROR] .env file not found.")
        print()
        print("  Create a file named '.env' in one of these folders:")
        print(f"    - {script_dir}/")
        print(f"    - {parent_dir}/")
        print()
        print("  Add this line inside it:")
        print()
        print("         GROQ_API_KEY=your_key_here")
        print()
        print("  If you need help, ask a member of the organisation.")
        print()
        sys.exit(1)

    with open(filepath, "r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                print(f"  [WARNING] .env line {line_number} is not valid. Skipping.")
                continue
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()


# ============================================================
# Validate API key
# ============================================================

def get_api_key() -> str:
    """Read and validate the Groq API key."""
    key = os.environ.get("GROQ_API_KEY", "").strip()

    if not key or key == "your_key_here":
        print()
        print("  [ERROR] GROQ_API_KEY is missing or still set to the placeholder.")
        print("  Open .env and set your real key.")
        print("  Get a free key at: https://console.groq.com")
        print("  Need help? Ask a member of the organisation.")
        print()
        sys.exit(1)

    return key


# ============================================================
# Groq API call
# ============================================================

def call_ai(system_prompt: str, user_prompt: str) -> str:
    """
    Send a system prompt and a user prompt to the AI via Groq.

    Note: temperature is set to 0.5 here — a balance between
    the creativity needed for engaging copy (higher temp)
    and the consistency needed for structured output (lower temp).
    """
    api_key = get_api_key()

    payload = json.dumps({
        "model":    GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user",   "content": user_prompt.strip()},
        ],
        "temperature": TEMPERATURE,
        "max_tokens":  MAX_TOKENS,
    }).encode("utf-8")

    req = urllib.request.Request(
        GROQ_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type":  "application/json",
            "User-Agent":    "python-urllib/3",
        },
    )

    print()
    print("  Sending your prompt to the AI...")

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data    = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"].strip()
    except urllib.error.HTTPError as e:
        status = e.code
        body   = e.read().decode("utf-8")

        if status == 401:
            print()
            print("  [ERROR] Authentication failed (HTTP 401).")
            print("  Your API key is invalid or has been revoked.")
            print("  Go to https://console.groq.com and check your key.")
            print()
        elif status == 429:
            print()
            print("  [ERROR] Too many requests too quickly (HTTP 429).")
            print("  Wait 60 seconds and try again.")
            print()
        else:
            print()
            print(f"  [ERROR] Unexpected API response (HTTP {status}).")
            print(f"  Details: {body}")
            print()
            print("  If this keeps happening, ask a member of the organisation for help.")
            print()
        sys.exit(1)
    except OSError:
        print()
        print("  [ERROR] Could not connect to api.groq.com.")
        print("  Check your internet connection and try again.")
        print()
        sys.exit(1)

    print("  Response received.")
    print()

    return content


# ============================================================
# Read job briefs from file
# ============================================================

def load_jobs(filepath: str = JOBS_FILE) -> list:
    """
    Read job briefs from a text file.
    Briefs are separated by '---' on its own line.
    Returns a list of brief strings.
    """
    if not os.path.exists(filepath):
        print()
        print(f"  [ERROR] '{filepath}' not found.")
        print(f"  Make sure '{filepath}' is in the same folder as posting.py.")
        print(f"  If you need help, ask a member of the organisation.")
        print()
        sys.exit(1)

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Split only on '---' that stands alone on its own line; ignore comment lines
    raw_chunks = re.split(r'^---$', content, flags=re.MULTILINE)
    jobs = []
    for chunk in raw_chunks:
        clean_lines = [l for l in chunk.split('\n') if not l.strip().startswith('#')]
        clean = '\n'.join(clean_lines).strip()
        if clean:
            jobs.append(clean)

    if not jobs:
        print(f"  [ERROR] No job briefs found in '{filepath}'.")
        sys.exit(1)

    return jobs


# ============================================================
# Generate index.html
# ============================================================

def format_posting(text: str, number: int, lang: str) -> str:
    """Turn one posting into an HTML card."""
    rtl = lang == "ar"
    label = f"الوظيفة {number}" if rtl else f"Position {number}"
    direction = "rtl" if rtl else "ltr"
    body = "\n".join(
        f"            <p>{html_lib.escape(line.strip())}</p>" if line.strip() else "            <br>"
        for line in text.split("\n")
    )
    return (
        f'        <div class="posting" lang="{lang}" dir="{direction}">\n'
        f'            <div class="posting-number">{label}</div>\n'
        f'{body}\n'
        f'        </div>'
    )


def generate_html(english: list, arabic: list, html_file: str = HTML_OUTPUT_FILE) -> None:
    """Write index.html with the English postings followed by the Arabic ones."""
    cards = ["        <h2>English</h2>"]
    cards += [format_posting(t, i, "en") for i, t in enumerate(english, start=1)]
    cards.append('        <h2 lang="ar" dir="rtl">العربية</h2>')
    cards += [format_posting(t, i, "ar") for i, t in enumerate(arabic, start=1)]
    html = HTML_TEMPLATE.replace(HTML_JOBS_PLACEHOLDER, "\n\n".join(cards))

    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"  {len(english) + len(arabic)} posting(s) written to '{html_file}'.")
    print()


# ============================================================
# YOUR PROMPTS -- edit only this section
# ============================================================
#
# This script has THREE sections to fill in:
#
# SYSTEM_PROMPT      The rules the AI must follow: structure constraints
#                    from your HR SKILLS.md and your hierarchy instruction
#                    (which takes priority when style and structure conflict).
#
# STYLE_REFERENCE    Paste the most relevant part of your journalist
#                    SKILLS.md here — your bio, persona description, or
#                    the system prompt you used in the first project.
#                    This excerpt is added directly to the system prompt,
#                    giving the AI a concrete example to model from.
#
# USER_PROMPT_TEMPLATE  The actual request for each job brief.
#                    Like in the previous project, {job_brief} is replaced
#                    automatically with each brief at runtime.
#
# Reminder: temperature is 0.5 — balanced between style and structure.
#           You have 50 free API calls per day.
# ============================================================

SYSTEM_PROMPT = """
You are a communications specialist writing job postings for a company.
Every posting must use this layout, with one blank line between sections:

[Title that makes the role sound worth applying for, including the exact position name]

PITCH: [company pitch, 2 sentences maximum]

REQUIREMENTS:
- Team: [from the brief]
- Contract: [from the brief]
- Required: [all required items]
- [any other field in the brief, such as Start, Salary or Nice to have, one per line]

APPLY NOW: [one sentence giving the reader a reason to act]

When style and structure conflict, structure takes priority.
Style applies to the title, pitch and closing. Keep requirements plain and exact.
Use only facts from the brief. Never invent a company name, pay, benefits or deadline.
Rewrite the brief's "Note" as the pitch in the style voice: address the reader as "you",
use vivid verbs and never copy its sentences. Do not list it as a requirement.
If something is not in the brief, leave it out.
Output plain text only: no Markdown, HTML, XML tags or text outside the layout.
"""

STYLE_REFERENCE = """
You write like Yazeed Alkesbeh, a MARCA journalist who has covered
men's football for over five years: energetic, precise and passionate.

Example of the voice:
"The Santiago Bernabéu roared to life the instant the whistle blew.
With every pass and tackle echoing through the packed arena,
Real Madrid seized the narrative."

Imitate its rhythm and vivid verbs, not its subject or facts.
Do not mention Yazeed, MARCA, Real Madrid, football or the match.
"""

USER_PROMPT_TEMPLATE = """
Here is the job brief to turn into a posting:

{job_brief}

Apply the structure and style from your instructions.
The posting must feel like it was written by the same person as all the others.
"""


LANGUAGE_PROMPT = """
LANGUAGE VERSION:
You will receive a finished English posting. Adapt it into Modern Standard Arabic.
This replaces the English wording and labels, but keeps the same layout, facts,
voice and order. Write natural, energetic Arabic, not a word-for-word translation.
Address the reader directly. Do not add or remove any information.
Use these labels: PITCH = نبذة, REQUIREMENTS = المتطلبات, APPLY NOW = قدّم الآن,
Team = الفريق, Contract = العقد, Required = المطلوب, Nice to have = يُفضّل,
Start = تاريخ البدء, Salary range = الراتب.
Keep technology names (Python, Go, REST APIs, Docker, Kubernetes, Figma, CRM) in English.
Translate every requirement value into Arabic too, such as team names, contract
type, start date, salary and skills. Only the technology names above stay in English.
Check Arabic grammar. Start the title with a correct verb such as "اصنع" or "قُد".
For taking ownership use "تتولى", never "تستولي".
Output only the Arabic posting.
"""

# ============================================================
# Run
# ============================================================

if __name__ == "__main__":
    load_env()

    jobs = load_jobs()
    print(f"\n  Found {len(jobs)} job brief(s) in '{JOBS_FILE}'.")

    # Build the full system prompt combining rules and style reference
    full_system_prompt = SYSTEM_PROMPT.strip() + "\n\nStyle reference:\n" + STYLE_REFERENCE.strip()

    english, arabic = [], []
    for i, job in enumerate(jobs, start=1):
        print(f"  Processing job {i}/{len(jobs)}...")
        posting = call_ai(full_system_prompt, USER_PROMPT_TEMPLATE.format(job_brief=job))
        english.append(posting)
        time.sleep(2)
        arabic.append(call_ai(full_system_prompt + "\n\n" + LANGUAGE_PROMPT.strip(), posting))
        time.sleep(2)

    generate_html(english, arabic)

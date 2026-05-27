# pip install youtube-transcript-api requests beautifulsoup4

import argparse
import re
import hashlib
import sqlite3
import urllib.parse
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, TranscriptsDisabled

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5-coder:7b"
MAX_CHARS = 40000
OUTPUT_DIR = r"G:\My Drive\07_Notes\0. Inbox"
LINKS_FILE = "links.txt"
DB_FILE = "processed_links.db"

PROMPT_TEMPLATE = """You are a precise content summarizer. Your task is to produce a clean Markdown document from the provided text. Follow this exact format and nothing else:

# [Title of the page or video — extract the most descriptive title from the content]


- TL;DR: [1-2 sentence summary of the core idea]
- Key points:
  - [bullet point 1]
  - [bullet point 2]
  - [bullet point 3]
  - [bullet point 4]
  - [bullet point 5]
  
# Summary
[Summary of text]

Source: {url}

Do NOT include any conversational text, greetings, explanations, or commentary outside this format. Do not prefix your response with anything — start directly with the # heading. Do not repeat these instructions.

Text to process:

{text}"""


def is_youtube_url(url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    hostname = parsed.hostname or ""
    return any(domain in hostname for domain in ["youtube.com", "youtu.be"])


def extract_video_id(url: str) -> str | None:
    parsed = urllib.parse.urlparse(url)
    params = urllib.parse.parse_qs(parsed.query)
    if "v" in params:
        return params["v"][0]
    if "youtu.be" in (parsed.hostname or ""):
        return parsed.path.lstrip("/")
    return None


def get_youtube_transcript(url: str) -> str | None:
    video_id = extract_video_id(url)
    if not video_id:
        print(f"[ERROR] Could not extract video ID from {url}")
        return None

    for lang in ("es", "en"):
        try:
            transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=[lang])
            lines = [item["text"] for item in transcript]
            text = " ".join(lines)
            print(f"  [OK] Transcript fetched ({lang}, {len(lines)} segments)")
            return text[:MAX_CHARS]
        except (NoTranscriptFound, TranscriptsDisabled):
            continue
        except Exception as e:
            print(f"  [WARN] Transcript attempt {lang} failed: {e}")
            continue

    print(f"[ERROR] No transcript available for {url} (tried: es, en)")
    return None


def get_webpage_text(url: str) -> str | None:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36"
        )
    }
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        response.encoding = response.apparent_encoding or "utf-8"
    except Exception as e:
        print(f"[ERROR] Failed to fetch {url}: {e}")
        return None

    soup = BeautifulSoup(response.text, "html.parser")

    for tag_name in ("script", "style", "nav", "footer"):
        for tag in soup.find_all(tag_name):
            tag.decompose()

    body = soup.find("body")
    text = body.get_text(separator="\n", strip=True) if body else soup.get_text(separator="\n", strip=True)

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()

    print(f"  [OK] Webpage fetched ({len(text)} chars)")
    return text[:MAX_CHARS]


def summarize_with_ollama(text: str, url: str) -> str | None:
    prompt = PROMPT_TEMPLATE.format(url=url, text=text)
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "options": {"num_ctx": 32768},
        "stream": False,
    }
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=600)
        response.raise_for_status()
        data = response.json()
        result = data.get("response", "").strip()
        if not result:
            print("[ERROR] Ollama returned empty response")
            return None
        return result
    except requests.exceptions.ConnectionError:
        print("[ERROR] Ollama is not running. Start it with 'ollama serve'")
        return None
    except Exception as e:
        print(f"[ERROR] Ollama call failed: {e}")
        return None


def extract_title(content: str, url: str) -> str:
    match = re.search(r"^#\s+(.+)", content, re.MULTILINE)
    if match:
        return match.group(1).strip()
    hash_suffix = hashlib.md5(url.encode()).hexdigest()[:8]
    return f"untitled_{hash_suffix}"


def sanitize_filename(name: str) -> str:
    sanitized = re.sub(r"[\\/:*?\"<>|]", "_", name)
    sanitized = sanitized.strip(" .")
    if len(sanitized) > 100:
        sanitized = sanitized[:100].rstrip("_")
    return sanitized


def save_markdown(content: str, url: str, output_dir: str) -> str | None:
    title = extract_title(content, url)
    safe_name = sanitize_filename(title)
    output_path = Path(output_dir)

    base = output_path / f"{safe_name}.md"
    final_path = base
    counter = 1
    while final_path.exists():
        final_path = output_path / f"{safe_name}_{counter}.md"
        counter += 1

    try:
        final_path.write_text(content, encoding="utf-8")
        return str(final_path)
    except Exception as e:
        print(f"[ERROR] Could not save file: {e}")
        return None


def read_links(filepath: str) -> list[str]:
    path = Path(filepath)
    if not path.exists():
        print(f"[WARN] {filepath} not found. Create it with one URL per line.")
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    urls = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        # Strip common markdown list prefixes: "- ", "* ", "+ "
        if len(stripped) > 2 and stripped[0] in "-*+" and stripped[1] == " ":
            stripped = stripped[2:]
        if stripped.startswith(("http://", "https://")):
            urls.append(stripped)
        else:
            print(f"[SKIP] Not a valid URL: {stripped}")
    return urls


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS processed (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL UNIQUE,
            processed_date TEXT NOT NULL,
            file_path TEXT NOT NULL
        )
    """)
    conn.commit()
    return conn


def is_already_processed(conn: sqlite3.Connection, url: str) -> bool:
    cur = conn.execute("SELECT 1 FROM processed WHERE url = ?", (url,))
    return cur.fetchone() is not None


def mark_processed(conn: sqlite3.Connection, url: str, file_path: str):
    conn.execute(
        "INSERT OR IGNORE INTO processed (url, processed_date, file_path) VALUES (?, ?, ?)",
        (url, datetime.now().isoformat(), file_path),
    )
    conn.commit()


def main():
    parser = argparse.ArgumentParser(description="Convert URLs to Markdown notes via Ollama")
    parser.add_argument("--limit", "-l", type=int, default=0, help="Only process first N URLs")
    args = parser.parse_args()

    output_path = Path(OUTPUT_DIR)
    output_path.mkdir(parents=True, exist_ok=True)

    conn = init_db(DB_FILE)

    urls = read_links(LINKS_FILE)
    if not urls:
        print("No URLs to process. Add URLs to links.txt and try again.")
        return

    if args.limit > 0:
        urls = urls[:args.limit]

    print(f"Processing {len(urls)} URL(s) -> {OUTPUT_DIR}\n")

    success = 0
    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] {url}")

        if is_already_processed(conn, url):
            print(f"  [SKIP] Already processed\n")
            continue

        if is_youtube_url(url):
            raw_text = get_youtube_transcript(url)
        else:
            raw_text = get_webpage_text(url)

        if not raw_text:
            print(f"  [SKIP] No content extracted\n")
            continue

        print(f"  [*] Sending to Ollama ({MODEL})...")
        markdown = summarize_with_ollama(raw_text, url)
        if not markdown:
            print(f"  [SKIP] LLM processing failed\n")
            continue

        markdown = markdown + f"\n\n---\n## FULLTEXT RETRIEVED\n\n{raw_text}"
        filepath = save_markdown(markdown, url, OUTPUT_DIR)
        if filepath:
            mark_processed(conn, url, filepath)
            success += 1
            print(f"  [SAVED] {filepath}\n")
        else:
            print(f"  [SKIP] File save failed\n")

    print(f"Done. {success}/{len(urls)} succeeded.")


if __name__ == "__main__":
    main()

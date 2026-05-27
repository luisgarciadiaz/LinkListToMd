# LinkListToMd — Agent Instructions

## Build & Run

```bash
pip install youtube-transcript-api requests beautifulsoup4
ollama pull qwen2.5-coder:7b
python linklist_to_md.py
```

## Script Architecture

- `linklist_to_md.py` — single-file script
- `links.txt` — input: one URL per line (`#` for comments)
- Output: `.md` files in `OUTPUT_DIR` (default: `G:\My Drive\07_Notes\0. Inbox`)

## Pipeline per URL

1. Classify as YouTube vs web
2. Extract raw text (transcript or scrape)
3. Send to Ollama with strict Markdown prompt
4. Parse title from LLM response, sanitize, save

## Key Constants (modifiable at top of script)

| Constant     | Default                         |
| ------------ | ------------------------------- |
| `MODEL`      | `qwen2.5-coder:7b`              |
| `MAX_CHARS`  | `40000`                         |
| `OUTPUT_DIR` | `G:\My Drive\07_Notes\0. Inbox` |
| `LINKS_FILE` | `links.txt`                     |

## Error Handling

Every URL is wrapped in try/except. Failures log to console and skip to next URL. No crash possible from a single bad URL.

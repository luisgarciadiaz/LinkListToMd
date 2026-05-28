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
| `NUM_CTX`    | `8192`                          |
| `KEEP_ALIVE` | `0` (unload immediately)        |
| `DELAY`      | `2` (seconds between URLs)      |
| `OUTPUT_DIR` | `G:\My Drive\07_Notes\0. Inbox` |
| `LINKS_FILE` | `links.txt`                     |

## CLI Flags

| Flag                  | Default            | Description                                            |
| --------------------- | ------------------ | ------------------------------------------------------ |
| `--limit` / `-l`      | `0` (all)          | Only process first N URLs                              |
| `--model` / `-m`      | `qwen2.5-coder:7b` | Ollama model name                                      |
| `--keep-alive` / `-k` | `0`                | `0`=unload after each, `5m`, `-1`=never unload         |
| `--delay` / `-d`      | `2.0`              | Seconds to sleep between URLs                          |
| `--num-ctx`           | `8192`             | Ollama context window size                             |
| `--batch-size` / `-b` | `0` (disabled)     | Process N URLs per batch, unload model between batches |

### Memory-saving tips

```bash
# Use a smaller model with aggressive unloading
python linklist_to_md.py --model qwen2.5:3b --keep-alive 0 --delay 2

# Process in batches of 5, unloading model between batches
python linklist_to_md.py --batch-size 5

# Process 3 URLs at a time with a smaller model
python linklist_to_md.py --model qwen2.5:3b --batch-size 3 --limit 10
```

## Error Handling

Every URL is wrapped in try/except. Failures log to console and skip to next URL. No crash possible from a single bad URL.

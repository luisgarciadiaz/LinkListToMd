# LinkListToMd

Process a list of URLs (YouTube videos and webpages) from `links.txt` and generate clean Markdown summary files via a local Ollama LLM.

## Requirements

- Python 3.10+
- [Ollama](https://ollama.ai/) running locally with `qwen2.5-coder:7b` pulled
- Dependencies:
  ```bash
  pip install youtube-transcript-api requests beautifulsoup4
  ```

## Usage

1. Create `links.txt` in the project root with one URL per line (lines starting with `#` are skipped):

   ```
   https://www.youtube.com/watch?v=dQw4w9WgXcQ
   https://en.wikipedia.org/wiki/Python_(programming_language)
   ```

2. Run:

   ```bash
   python linklist_to_md.py
   ```

3. Output `.md` files are saved to the configured output directory (default: `G:\My Drive\07_Notes\0. Inbox`).

## How It Works

- **YouTube URLs** (`youtube.com`, `youtu.be`) — fetches the video transcript via `youtube-transcript-api` (tries Spanish first, then English).
- **Web URLs** — fetches and parses the page with `requests` + `BeautifulSoup`, stripping `script`/`style`/`nav`/`footer` tags.
- Extracted text (capped at 40,000 chars) is sent to the local Ollama instance with `num_ctx=32768`.
- The LLM generates a structured Markdown note with a title, TL;DR, key points, and source link.
- Files are saved as `{sanitized_title}.md` with duplicate handling.

## Configuration

Edit the constants at the top of `linklist_to_md.py`:

| Constant     | Default                         | Description                         |
| ------------ | ------------------------------- | ----------------------------------- |
| `MODEL`      | `qwen2.5-coder:7b`              | Ollama model name                   |
| `MAX_CHARS`  | `40000`                         | Character cap on raw extracted text |
| `OUTPUT_DIR` | `G:\My Drive\07_Notes\0. Inbox` | Output directory for `.md` files    |
| `LINKS_FILE` | `links.txt`                     | Input file with URLs                |

## Project Files

- `linklist_to_md.py` — Main script
- `links.txt` — Input URL list (create this)
- `AGENTS.md` — Agent instructions for AI coding assistants
- `Changelog.md` — Version history

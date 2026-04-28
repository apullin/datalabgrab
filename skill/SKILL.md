---
description: Convert a PDF (or other document) to markdown via datalab.to. Downloads from URL if needed, extracts images into a subdirectory, and rewrites markdown image paths. Use when the user says "datalabgrab this", asks to convert a document with datalab, or shares a document URL and wants markdown.
---

# datalabgrab

Convert a document to AI-readable markdown via [datalab.to](https://datalab.to), with extracted images organized into a self-contained subdirectory.

## Inputs

- A document **URL** or **local file path** (PDF, DOCX, or other supported format).
- Optional output directory (default: current working directory).

## Steps

1. **Check `DATALAB_API_KEY` is set.** If not, ask the user to `export DATALAB_API_KEY=...` (keys at <https://www.datalab.to/app/keys>) or to pass `--api-key` directly. Don't proceed without a key.

2. **Check Python deps.** Run `python3 -c "import datalab_sdk, requests"` — if it fails, install with `pip install datalab-python-sdk requests`.

3. **Resolve the input.**
   - If a URL: download to a temp file with `curl -L -o /tmp/<basename> <url>`.
   - If a local path: use as-is.

4. **Convert.** Run:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/datalabgrab.py" convert <input-path> -o <output-dir>
   ```
   Default mode is `balanced`. For dense/scanned PDFs add `--mode accurate`. For quick drafts, `--mode fast`. Limit pages with `--max-pages N` if the user just wants a preview.

5. **Report.** The script writes:
   - Markdown: `<output-dir>/<stem>/<stem>.md`
   - Images: `<output-dir>/<stem>/<stem>.images/`

   Tell the user both paths.

## Notes

- **Result TTL**: Datalab keeps results for ~1 hour. If a conversion completes but images don't make it into the output, use the `recover` subcommand while the result is still cached:
  ```bash
  python3 "${CLAUDE_SKILL_DIR}/datalabgrab.py" recover <request_id> \
      --images-dir <out>/<stem>/<stem>.images \
      --md-file <out>/<stem>/<stem>.md
  ```

- **Pricing**: Datalab requires a paid monthly subscription. See the [project README](https://github.com/apullin/datalabgrab) for context.

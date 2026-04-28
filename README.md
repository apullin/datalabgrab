# datalabgrab

A small wrapper around the [Datalab](https://www.datalab.to) document-conversion
API that fixes one specific annoyance: the official `datalab convert` CLI emits
images flat next to the markdown, with no flag to nest them in a subdirectory
or rewrite the markdown's `![](...)` references to match.

## Why this exists

It's a quality of life automation that helps with agentic coding.

Neither the Datalab Python SDK's `ConversionResult.save_output()` nor the
`datalab convert` CLI organizes images into a subdirectory or rewrites the
markdown's image references. They write everything flat. This wrapper just
fills that gap.

**TODO**: I should ship a Claude skill along with this, "datalabgrab this PDF, http://...pdf"

## Editorial on Datalab pricing

The [datalab.to](https://datalab.to) service is GREAT for converting PDF files to AI-readable MD files, especially older CPU reference manuals and datasheets, thus super-powering the agent to make
quick work of a project. I used this heavily for the [llvm-99](https://github.com/apullin/llvm-tms9900) and [llvm-8085](https://github.com/apullin/llvm-8085) projects, which spawned this script, letting the agent read diagrams in-context, all as a local bundle.

Sadly, Datalab uses an awful pricing model that requires a $25/mo subscription, without letting casual users just pay "a la carte" for conversions.
Given that reality, I encourage users to proxy CC numbers with Privacy.com , which will allow you to easily convert your documents with the $5 credit for each new account.
A project to fully automate this process and wrap around datalabgrab may follow.

## Install

```
pip install datalab-python-sdk requests
```

The `datalab` CLI from `datalab-python-sdk` is required for the `convert`
subcommand.

## Configure

Get a key from <https://www.datalab.to/app/keys> and either:

```
export DATALAB_API_KEY=...
```

…or pass `--api-key` on the command line.

## Usage

### `convert` — full conversion + organize

Submits a document, polls until done, and post-processes:

- moves extracted images into `<stem>.images/`
- rewrites markdown image paths to point at that subdirectory

```
./datalabgrab.py convert document.pdf -o ./out --mode accurate
# -> out/document/document.md
# -> out/document/document.images/*.png
```

Flags: `--mode {fast,balanced,accurate}` (default `balanced`), `--max-pages`,
`--page-range`, `--images-subdir`, `--api-key`.

### `recover` — rescue images from a still-cached request

Datalab keeps results for ~1 hour after processing. If your original run
dropped images or you need to re-extract them without re-billing the
conversion, fetch them by `request_id`:

```
./datalabgrab.py recover <request_id> \
    --images-dir ./out/document/document.images \
    --md-file ./out/document/document.md
```

Hits `GET /api/v1/convert/{request_id}`, base64-decodes the `images` field,
and (optionally) rewrites image paths in a given markdown file.

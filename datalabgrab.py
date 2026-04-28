#!/usr/bin/env python3
"""Datalab document-conversion helper.

Subcommands:
  convert  — submit a document via `datalab convert`, organize images into a
             subdirectory, and rewrite the markdown image paths to match.
  recover  — pull images (and optionally rewrite a markdown file) from a
             still-cached Datalab request_id. Results are kept ~1 hour after
             completion, so this is a rescue tool, not a re-run.
"""

import argparse
import base64
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import requests

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".tiff", ".bmp", ".svg"}


def find_images(directory: Path) -> list[Path]:
    return [f for f in directory.iterdir() if f.suffix.lower() in IMAGE_EXTS]


def rewrite_image_paths(md_path: Path, images_subdir: str) -> None:
    md = md_path.read_text(encoding="utf-8")

    def repl(m):
        alt, src = m.group(1), m.group(2)
        if "/" in src or src.startswith(("http:", "https:")):
            return m.group(0)
        return f"![{alt}]({images_subdir}/{src})"

    md_path.write_text(re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", repl, md), encoding="utf-8")


def cmd_convert(args):
    filepath = Path(args.file).resolve()
    if not filepath.is_file():
        sys.exit(f"Error: {filepath} not found.")

    stem = filepath.stem
    out = Path(args.output_dir).resolve()
    images_subdir = args.images_subdir or f"{stem}.images"

    # `datalab convert` writes output_dir/<stem>/<stem>.md with images flat
    # alongside it; we move them into a subdir below.
    sdk_out = out / stem

    cmd = [
        "datalab", "convert", str(filepath),
        "-o", str(out),
        "--format", "markdown",
        "--max_polls", "9999",
        "--poll_interval", "2",
        "--mode", args.mode,
    ]
    if args.api_key:
        cmd += ["--api_key", args.api_key]
    if args.max_pages:
        cmd += ["--max_pages", str(args.max_pages)]
    if args.page_range:
        cmd += ["--page_range", args.page_range]

    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    if result.returncode != 0:
        sys.exit(result.returncode)

    md_path = sdk_out / f"{stem}.md"
    if not md_path.is_file():
        sys.exit(f"Error: expected {md_path} but not found.")

    images = find_images(sdk_out)
    if images:
        images_dir = sdk_out / images_subdir
        images_dir.mkdir(exist_ok=True)
        for img in images:
            shutil.move(str(img), str(images_dir / img.name))
        print(f"Moved {len(images)} images to {images_dir}/")
        rewrite_image_paths(md_path, images_subdir)
        print(f"Rewrote image paths in {md_path}")

    print(f"Done. Output in {sdk_out}/")


def cmd_recover(args):
    api_key = args.api_key or os.environ.get("DATALAB_API_KEY")
    if not api_key:
        sys.exit("Error: DATALAB_API_KEY not set and --api-key not provided.")

    url = f"https://www.datalab.to/api/v1/convert/{args.request_id}"
    print(f"Fetching {url} ...")
    resp = requests.get(url, headers={"X-API-Key": api_key})
    if resp.status_code != 200:
        sys.exit(f"HTTP {resp.status_code}: {resp.text[:500]}")

    data = resp.json()
    status = data.get("status", "unknown")
    if status != "complete":
        sys.exit(f"Result not complete (status={status}). Results expire 1 hour after completion.")

    images = data.get("images") or {}
    if not images:
        sys.exit("No images in result.")

    args.images_dir.mkdir(parents=True, exist_ok=True)
    for filename, b64 in images.items():
        dest = args.images_dir / filename
        dest.write_bytes(base64.b64decode(b64))
        print(f"  Saved: {filename}")

    print(f"Saved {len(images)} images to {args.images_dir}/")

    if args.md_file:
        if not args.md_file.is_file():
            sys.exit(f"Error: markdown file not found: {args.md_file}")
        rewrite_image_paths(args.md_file, args.images_dir.name)
        print(f"Rewrote image paths in {args.md_file}")


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--api-key", help="Datalab API key (or set DATALAB_API_KEY)")

    parser = argparse.ArgumentParser(description="Datalab document-conversion helper.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_conv = sub.add_parser("convert", parents=[common],
                            help="Convert a document and organize images into a subdirectory.")
    p_conv.add_argument("file", help="Document to convert")
    p_conv.add_argument("-o", "--output-dir", default=".", help="Output directory")
    p_conv.add_argument("--images-subdir", help="Images subdirectory name (default: <stem>.images)")
    p_conv.add_argument("--mode", choices=["fast", "balanced", "accurate"], default="balanced")
    p_conv.add_argument("--max-pages", type=int)
    p_conv.add_argument("--page-range")
    p_conv.set_defaults(func=cmd_convert)

    p_rec = sub.add_parser("recover", parents=[common],
                           help="Recover images from a still-cached request_id (1-hour TTL).")
    p_rec.add_argument("request_id", help="Datalab request ID to recover")
    p_rec.add_argument("--images-dir", required=True, type=Path,
                       help="Directory to write recovered images into")
    p_rec.add_argument("--md-file", type=Path,
                       help="Markdown file to rewrite image paths in (optional)")
    p_rec.set_defaults(func=cmd_recover)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

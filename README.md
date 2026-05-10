# grid-maker

> **Note**: This entire project was written by AI (Claude Code: Sonnet 4.5, and Antigravity: Gemini 3 Pro (High)). All code, architecture decisions, and implementation details were generated through AI assistance.
>
> I am a strong advocate for never mixing generated code into real repos.
> Projects like these should clearly disclose as such.

## What It Is

A small command-line tool that takes a folder of images, arranges them into a grid, and automatically reduces the output PNG to fit under a target file size (default **2 MB**) — so the result can be uploaded to image boards like 4chan that enforce upload limits.

Images are placed in **natural numeric order** (`1.png`, `2.png`, …, `9.png`, `10.png`, `11.png`), not lexicographic order, so a folder of numbered frames assembles the way you'd expect.

## Features

- **Natural-order sorting** — `1, 2, 3, ..., 9, 10, 11` instead of `1, 10, 11, 2, 3, ...`
- **Optimized grid layouts** for 1–12 images (e.g. 4 → 2×2, 6 → 2×3, 9 → 3×3, 10 → 2×5)
- **Aspect-ratio preservation** with letterboxing (or `--no-aspect` to stretch)
- **Auto file-size reduction** — iteratively downscales until the PNG fits under the target MB
- **Optional logo overlay** in the bottom-right corner (uses `./logo.png` if present)
- **Configurable** cell size, grid shape, padding, and target size

## Install

```bash
pip install -r requirements.txt
```

Requires Python 3.8+.

## Usage

```bash
python gridmaker.py ./images
```

### Examples

```bash
# Basic — auto-pick grid shape, output to image_grid.png, target 2 MB
python gridmaker.py ./images

# Custom output filename
python gridmaker.py ./photos -o collage.png

# Force a specific grid shape (rows cols)
python gridmaker.py ./imgs -g 4 5

# Set per-cell target dimensions
python gridmaker.py ./pics -s 300 300

# Allow up to 5 MB instead of 2 MB
python gridmaker.py ./imgs -t 5.0

# Stretch images to fill cells (skip aspect-ratio padding)
python gridmaker.py ./pics --no-aspect

# Add padding between cells
python gridmaker.py ./imgs -p 10

# Skip the logo
python gridmaker.py ./imgs --no-logo

# Skip auto file-size reduction
python gridmaker.py ./imgs --no-reduce
```

### All flags

| Flag | Description |
| --- | --- |
| `folder` | Path to folder containing images (PNG/JPG/JPEG) |
| `-o, --output` | Output filename (default `image_grid.png`) |
| `-s, --size W H` | Target size for each cell |
| `-g, --grid R C` | Force specific grid dimensions |
| `-t, --target` | Target file size in MB (default `2.0`) |
| `--no-reduce` | Disable automatic file size reduction |
| `--no-logo` | Disable logo overlay |
| `--no-aspect` | Stretch images to fill cells |
| `-p, --padding` | Padding between cells in pixels (default `0`) |

## How It Works

1. Scans the input folder for `.png`, `.jpg`, `.jpeg` files.
2. Sorts them with a natural-number-aware key, so `10.png` comes after `9.png`.
3. Picks a grid shape (or uses `-g`).
4. Resizes each image to a uniform cell size, preserving aspect ratio with white letterboxing by default.
5. Pastes them into a single PNG.
6. If the saved PNG exceeds the target size, iteratively rescales the whole grid (90% per pass) until it fits, with a 100×100 minimum-dimension floor.

## License

**CC0 1.0 Universal (Public Domain)**

This work has been dedicated to the public domain under CC0 1.0 Universal.

You can:
- Use this code for any purpose (commercial, personal, educational, etc.)
- Modify and distribute it freely
- Use it without any attribution required

To the extent possible under law, the author has waived all copyright and related rights to this work.

For more information: [https://creativecommons.org/publicdomain/zero/1.0/](https://creativecommons.org/publicdomain/zero/1.0/)

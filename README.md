<div align="center">

<img src="assets/banner.svg" alt="BorderTileAtlas · A lower-right tile gives up the first column and row and excludes bottom padding" width="100%">

**Plan overlapping raster windows and inspect exactly which pixels each prediction writes back.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/BorderTileAtlas/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

A model can use overlapping context while each output pixel is written **exactly once**. Select a tile in the [offline map](demo/index.html) to compare the read crop and write rectangle.

[Open the desktop preview](assets/browser.png)

## One minute · Keep seams away from tile edges

Run a 6 × 5 model window at strides 4 × 3. With `"ownership_mode":"center"`, the lower-right tile drops a one-pixel margin on top and left. Try **Center seams** in the [offline demo](demo/index.html).

Run from the checkout with Python 3.11+. No install needed.

```bash
python bordertileatlas.py examples/center_seams.json --json
```

[Input](examples/center_seams.json) · [Full report](examples/center_seams.report.json) · Exit `0` · `details.windows[3]`

```json
{
  "window": [
    4,
    3,
    6,
    5
  ],
  "valid": [
    6,
    4
  ],
  "pad_right_bottom": [
    0,
    1
  ],
  "ownership": [
    5,
    4,
    5,
    3
  ],
  "local_crop": [
    1,
    1,
    5,
    3
  ]
}
```

Use `local_crop` for the tile read and `ownership` for the mosaic write. Both are zero-based `[x,y,width,height]`. Each interior boundary moves by `floor((tile − stride) / 2)` into the overlap. The later tile receives any odd extra pixel. Outer edges stay clipped to the source. Default `stride` keeps the original plan. There is no blending or resampling.

<img src="assets/demo.svg" alt="center_seams.json · BorderTileAtlas terminal output and exit 0" width="100%">

## Why BorderTileAtlas?

- Two windows write one pixel.
- An edge is uncovered.
- Padding consumes most of a tile.

<img src="assets/concept.svg" alt="A lower-right tile gives up the first column and row and excludes bottom padding" width="100%">

The bottom-right read starts at `[1,1]` inside the tile. Write its **5 × 3** pixels at `[5,4]` in the full raster. Switch to stride mode in the demo to see the seam move.

## Quick start

Open [demo/index.html](demo/index.html) locally in your browser. Select either fixture or edit the input.

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python bordertileatlas.py examples/clean.json
python -m pip install .
bordertileatlas examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
bordertileatlas examples/flagged.json
```

## How it works

Plan raster inference windows and a non-overlapping ownership crop.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from bordertileatlas import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["max_pad_fraction"] = 0
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "tiles": 6,
  "owned_pixels": 63,
  "padded_pixels": 8,
  "pad_fraction": 0.08333333333333333
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
bordertileatlas examples/clean.json --json > report.json
```

## Input and output

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `width` | `9` | `2` |
| `height` | `7` | `3` |
| `tile_width` | `4` | `8` |
| `tile_height` | `4` | `8` |
| `stride_x` | `3` | `4` |
| `stride_y` | `3` | `4` |
| `max_pad_fraction` | `0.2` | `0.2` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `tiles` | `6` | `1` |
| `owned_pixels` | `63` | `6` |
| `padded_pixels` | `8` | `58` |
| `pad_fraction` | `0.08333333333333333` | `0.90625` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
bordertileatlas [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

The field guide below describes the assumptions and edge cases for this calculation.

## Field guide

### Plan tiled inference without holes or duplicate writes

Large remote-sensing rasters rarely divide cleanly into a model's input tile size. Overlapping tiles provide context but can cause double writes, uncovered edges or predictions written into padded areas. BorderTileAtlas separates the inference window from its unique output ownership rectangle and makes the padding budget explicit.

| Feature | Output |
|---|---|
| Tile grid | Requested windows with regular strides |
| Border handling | Valid read size and right/bottom padding |
| Ownership | Disjoint output rectangles covering every original pixel |
| Padding budget | Padded pixel count and fraction of inference pixels |
| Integration | Downloadable JSON plan and Python API without raster I/O |

### Quick start

### Interactive browser

[Download ZIP](https://github.com/llwwx/BorderTileAtlas/archive/refs/heads/main.zip), extract it and open `demo/index.html` locally in a modern browser (GitHub previews source, not a running app). Edit input, click **Analyze**, and use **Download JSON** to save the complete plan.

### Python CLI

Python 3.11+, standard library only. Run from the extracted repository directory:

```bash
python bordertileatlas.py examples/clean.json
python bordertileatlas.py examples/flagged.json --json
```

Optional local installation if build tools are available:

```bash
python -m pip install .
bordertileatlas examples/clean.json --json
```

No network, GPU, raster library or API key is needed to generate plans from source or the supplied HTML.

### Worked example

The [clean fixture](examples/clean.json) covers a 9 × 7 image with 4 × 4 inference windows and stride 3 along each axis.

```json
{
  "width": 9,
  "height": 7,
  "tile_width": 4,
  "tile_height": 4,
  "stride_x": 3,
  "stride_y": 3,
  "max_pad_fraction": 0.2
}
```

| Fixture | Tiles | Owned pixels | Padded pixels | Pad fraction | Exit |
|---|---:|---:|---:|---:|---:|
| [9 × 7 raster](examples/clean.report.json) | 6 | 63 | 8 | 8.33% | 0 |
| [2 × 3 raster, 8 × 8 tile](examples/flagged.report.json) | 1 | 6 | 58 | 90.63% | 1 |

Numbers are actual synthetic-fixture measurements. The clean 3 × 2 grid contains 96 inference pixels (including overlaps and padding); the 63 owned pixels equal the original 9 × 7 coverage.

### Output contract: use the correct rectangle

Dimensions and strides are integers from 1 to 10,000,000. Strides cannot exceed their tile sizes. `max_pad_fraction` is between 0 and 1; up to 100,000 windows are accepted.

Each entry in `details.windows` contains:

| Field | Value | Interpretation |
|---|---|---|
| `window` | [x, y, tw, th] | Requested inference window, global image coordinates |
| `valid` | [vw, vh] | In-bounds pixels to read |
| `pad_right_bottom` | [tw−vw, th−vh] | Padding required to fill the input tile |
| `ownership` | [x, y, ow, oh] | Unique global destination rectangle |
| `local_crop` | [left, top, ow, oh] | Source rectangle within the prediction, present only in `center` mode |

For example, the last window in the first row starts at x=6, y=0. It requests a 4 × 4 tile, reads only 3 × 4, pads one column, and owns 3 × 3 pixels. This example uses the default `stride` mode. In `center` mode, interior seams move into the overlap while the last row and column still reach the image border.

### Stitch predictions exactly once

Read the valid window, pad to the requested shape, then infer. For each `entry` in `details.windows`, use the global destination and the corresponding local crop. This example assumes the prediction has its spatial axes first. Only the default mode always reads from the top left.

```python
x, y, ow, oh = entry["ownership"]
left, top, _, _ = entry.get("local_crop", [0, 0, ow, oh])
output[y : y + oh, x : x + ow] = tile_prediction[top : top + oh, left : left + ow]
```

Trailing channels remain intact. No padded pixel is copied. The case where overlapping receptive-field context changes a model's prediction is separate from this deterministic ownership rule.

`--json` returns `schema_version`, `ok`, `summary`, and `details` including all windows and grid dimensions. Exit codes: **0** = padded fraction within threshold, **1** = threshold exceeded, **2** = invalid input.

### Python API

```python
import json
from pathlib import Path
from bordertileatlas import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["details"]["windows"][-1])
```

### Scope and limits

Top-left-anchored grid; right/bottom padding only. The tool does not read images, resample georeferencing, choose padding pixel values or perform weighted blending. It produces an exact ownership plan, not a prediction-quality guarantee.

The browser refuses pixel totals outside JavaScript's exact safe integer range; use the Python CLI for exact large integer counts. The visualization summarizes large plans rather than drawing every rectangle; the complete JSON still contains all accepted windows.

### Development and validation

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

Tests verify ownership of each original pixel, local-crop reconstruction across different tile/stride combinations, padding counts and exact large-integer totals. [CI](.github/workflows/ci.yml) builds wheels and verifies installed command-line usage on Linux, Windows and macOS. Optional Chromium demo/download checks: [tools/check_browser.py](tools/check_browser.py) (requires Playwright/Chromium).

[Issues](https://github.com/llwwx/BorderTileAtlas/issues) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [0BSD license](LICENSE)

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)

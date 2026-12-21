<div align="center">

<h1>BorderTileAtlas</h1>

<p><strong>Separate overlapping inference windows from output ownership</strong></p>

<p>Exact raster coverage · explicit border padding · reproducible tile plans</p>

<p>
  <a href="https://github.com/llwwx/BorderTileAtlas/actions/workflows/ci.yml"><img src="https://github.com/llwwx/BorderTileAtlas/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.11+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-0BSD-475569?style=flat-square" alt="0BSD license"></a>
  <img src="https://img.shields.io/badge/offline-local%20first-0D9488?style=flat-square" alt="Offline, local first">
</p>

<p><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="https://github.com/llwwx/BorderTileAtlas/archive/refs/heads/main.zip">Download ZIP</a> · <a href="examples/">Example data</a> · <a href="tests/">Tests</a></p>



<img src="assets/browser.png" alt="Local browser visualization of ownership and padded tile windows" width="900">
</div>

## Plan tiled inference without holes or duplicate writes

Large remote-sensing rasters rarely divide cleanly into a model's input tile size. Overlapping tiles provide context but can cause double writes, uncovered edges or predictions written into padded areas. BorderTileAtlas separates the inference window from its unique output ownership rectangle and makes the padding budget explicit.

| Feature | Output |
|---|---|
| Tile grid | Requested windows with regular strides |
| Border handling | Valid read size and right/bottom padding |
| Ownership | Disjoint output rectangles covering every original pixel |
| Padding budget | Padded pixel count and fraction of inference pixels |
| Integration | Downloadable JSON plan and Python API without raster I/O |

## Quick start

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

## Worked example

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

<img src="assets/demo.svg" alt="Computed fixture output summaries" width="760">

Numbers are actual synthetic-fixture measurements. The clean 3 × 2 grid contains 96 inference pixels (including overlaps and padding); the 63 owned pixels equal the original 9 × 7 coverage.

## Output contract: use the correct rectangle

Dimensions and strides are integers from 1 to 10,000,000. Strides cannot exceed their tile sizes. `max_pad_fraction` is between 0 and 1; up to 100,000 windows are accepted.

Each entry in `details.windows` contains:

| Field | Value | Interpretation |
|---|---|---|
| `window` | [x, y, tw, th] | Requested inference window, global image coordinates |
| `valid` | [vw, vh] | In-bounds pixels to read |
| `pad_right_bottom` | [tw−vw, th−vh] | Padding required to fill the input tile |
| `ownership` | [x, y, ow, oh] | Unique global destination rectangle |

For example, the last window in the first row starts at x=6, y=0. It requests a 4 × 4 tile, reads only 3 × 4, pads one column, and owns 3 × 3 pixels. All output rectangles use top-left stride cells; the final row/column extends to the image border.

### Stitch predictions exactly once

Read the valid window, pad to the requested shape, then infer. Given a prediction with spatial axes first (for example a NumPy array), place the local top-left crop into its unique global output rectangle:

```python
output[y : y + oh, x : x + ow] = tile_prediction[:oh, :ow]
```

Trailing channels remain intact. No padded pixel is copied. The case where overlapping receptive-field context changes a model's prediction is separate from this deterministic ownership rule.

`--json` returns `schema_version`, `ok`, `summary`, and `details` including all windows and grid dimensions. Exit codes: **0** = padded fraction within threshold, **1** = threshold exceeded, **2** = invalid input.

## Python API

```python
import json
from pathlib import Path
from bordertileatlas import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["details"]["windows"][-1])
```

## Scope and limits

Top-left-anchored grid; right/bottom padding only. The tool does not read images, resample georeferencing, choose padding pixel values or perform weighted blending. It produces an exact ownership plan, not a prediction-quality guarantee.

The browser refuses pixel totals outside JavaScript's exact safe integer range; use the Python CLI for exact large integer counts. The visualization summarizes large plans rather than drawing every rectangle; the complete JSON still contains all accepted windows.

## Development and validation

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

Tests verify ownership of each original pixel, local-crop reconstruction across different tile/stride combinations, padding counts and exact large-integer totals. [CI](.github/workflows/ci.yml) builds wheels and verifies installed command-line usage on Linux, Windows and macOS. Optional Chromium demo/download checks: [tools/check_browser.py](tools/check_browser.py) (requires Playwright/Chromium).

[Issues](https://github.com/llwwx/BorderTileAtlas/issues) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [0BSD license](LICENSE)

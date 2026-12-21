# BorderTileAtlas

[![CI](https://github.com/llwwx/BorderTileAtlas/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/llwwx/BorderTileAtlas/actions/workflows/ci.yml)

**Plan raster inference windows and a non-overlapping ownership crop.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Interactive local demo

Open [demo/index.html](demo/index.html) in a browser. Edit JSON or select a fixture, then inspect the plot and diagnostic JSON. No upload or network required. Download the complete JSON plan after analysis. Use the CLI for large inputs, including any total number of inference pixels beyond the browser safe integer range.

![Actual browser demo](assets/browser.png)

## Why

Generate stride windows, right/bottom padding and ownership crops across a rectangular image. Every original pixel belongs to one output core; overlapping inference context stays available.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
bordertileatlas examples/clean.json
bordertileatlas examples/flagged.json --json
```

Or run without installing: `python bordertileatlas.py examples/clean.json`.

## Input contract

width,height,tile_width,tile_height,stride_x,stride_y integers from 1 to 10,000,000; strides <= tile sizes; max_pad_fraction 0..1. Max 100000 windows. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from bordertileatlas import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
tiles: 6
owned_pixels: 63
padded_pixels: 8
pad_fraction: 0.08333333333333333
exit: 0
```
### Flagged fixture

```text
tiles: 1
owned_pixels: 6
padded_pixels: 58
pad_fraction: 0.90625
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Top-left anchored grid; pad only right/bottom. Ownership uses top-left stride cells, with the last row and column extending to the image boundary. An overlap belongs to exactly one output core, not to the earliest tile covering it. No weighted blending or image reading.

### Stitch output tiles without double writing

Each `window=[x,y,tw,th]` is a requested tile in global image coordinates. Read `valid=[vw,vh]` pixels, pad to the tile size, and infer. Each `ownership=[x,y,ow,oh]` is the unique global output rectangle; the corresponding local prediction crop begins at `[0,0]`. For an array with spatial axes first (e.g. NumPy):

```python
output[y : y + oh, x : x + ow] = tile_prediction[:oh, :ow]
```

Padding is never written to the output, and the ownership rectangles together cover all original pixels exactly once. For non-spatial trailing channels, keep them intact as in the example.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

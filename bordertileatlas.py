"""Plan raster inference windows and a non-overlapping ownership crop."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "BorderTileAtlas"
TAGLINE = "Plan raster inference windows and a non-overlapping ownership crop."


def _axis_crop(index, count, tile, stride, valid, centered):
    """Return local offset and extent. Place internal seams halfway into overlap."""
    margin = (tile - stride) // 2 if centered else 0
    start = margin if index else 0
    stop = valid if index == count - 1 else stride + margin
    return start, stop - start


def analyze(data, base_dir):
    w, h, tw, th, sx, sy = [
        integer(data[k], 1, 10**7)
        for k in ("width", "height", "tile_width", "tile_height", "stride_x", "stride_y")
    ]
    mode = data.get("ownership_mode", "stride")
    if mode not in ("stride", "center"):
        raise ValueError("ownership_mode must be stride or center")
    centered = mode == "center"
    cap = num(data["max_pad_fraction"])
    if sx > tw or sy > th or not 0 <= cap <= 1:
        raise ValueError("stride or threshold")
    nx = max(1, (max(0, w - tw) + sx - 1) // sx + 1)
    ny = max(1, (max(0, h - th) + sy - 1) // sy + 1)
    if nx * ny > 100000:
        raise ValueError("window count exceeds limit")
    out = []
    pad = 0
    owned = 0
    for iy in range(ny):
        y = iy * sy
        for ix in range(nx):
            x = ix * sx
            vw = min(tw, w - x)
            vh = min(th, h - y)
            left, ow = _axis_crop(ix, nx, tw, sx, vw, centered)
            top, oh = _axis_crop(iy, ny, th, sy, vh, centered)
            pad += tw * th - vw * vh
            owned += ow * oh
            out.append(
                {
                    "window": [x, y, tw, th],
                    "valid": [vw, vh],
                    "pad_right_bottom": [tw - vw, th - vh],
                    "ownership": [x + left, y + top, ow, oh],
                }
            )
            if centered:
                out[-1]["local_crop"] = [left, top, ow, oh]
    frac = pad / (len(out) * tw * th)
    return report(
        frac <= cap,
        {"tiles": len(out), "owned_pixels": owned, "padded_pixels": pad, "pad_fraction": frac},
        {"windows": out, "grid": [nx, ny]},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Optional browser smoke test with playwright and Chromium."""

import json
import math
import os
from pathlib import Path

from playwright.sync_api import sync_playwright


def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-15)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b, strict=True))
    return a == b


root = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM_EXECUTABLE"), args=["--no-sandbox"]
    )
    page = browser.new_page(viewport={"width": 1280, "height": 770}, accept_downloads=True)
    page.goto((root / "demo/index.html").as_uri())
    for case, status in [("clean", "PASS"), ("flagged", "REVIEW")]:
        page.locator("#" + case).click()
        data = json.loads((root / "examples" / (case + ".json")).read_text(encoding="utf8"))
        assert page.locator("#status").inner_text() == status
        assert same(
            page.evaluate("(x)=>window.analyze(x)", data),
            json.loads((root / "examples" / (case + ".report.json")).read_text(encoding="utf8")),
        )
    with page.expect_download() as event:
        page.locator("#download").click()
    downloaded = json.loads(event.value.path().read_text(encoding="utf-8"))
    assert downloaded == json.loads(page.locator("#output").text_content())
    page.locator("#input").fill("{}")
    assert page.locator("#download").is_disabled()
    assert page.locator("#status").inner_text() == "EDITED · ANALYZE"
    assert page.locator("#output").text_content() == ""
    page.locator("#input").fill(
        json.dumps(
            {
                "width": 10000000,
                "height": 10000000,
                "tile_width": 9999900,
                "tile_height": 9999900,
                "stride_x": 10,
                "stride_y": 10,
                "max_pad_fraction": 1,
            }
        )
    )
    page.locator("#run").click()
    assert page.locator("#status").inner_text() == "INVALID INPUT"
    assert "Python CLI for exact counts" in page.locator("#chart").inner_text()
    page.locator("#clean").click()
    page.locator("#center_seams").click()
    expected = json.loads(
        (root / "examples" / "center_seams.report.json").read_text(encoding="utf8")
    )
    source = json.loads((root / "examples" / "center_seams.json").read_text(encoding="utf8"))
    assert json.loads(page.locator("#input").input_value()) == source
    assert same(json.loads(page.locator("#output").text_content()), expected)
    assert page.locator("#status").inner_text() == ("PASS" if expected["ok"] else "REVIEW")
    with page.expect_download() as saved:
        page.locator("#download").click()
    assert same(json.loads(saved.value.path().read_text(encoding="utf8")), expected)
    page.locator("#input").fill("{}")
    assert page.locator("#download").is_disabled()
    assert not page.locator("#output").text_content()
    page.locator("#center_seams").click()
    page.set_viewport_size({"width": 400, "height": 860})
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    page.locator("#input").fill("{")
    page.locator("#run").click()
    assert page.locator("#status").inner_text() == "INVALID INPUT"
    browser.close()
print("Browser checks passed")

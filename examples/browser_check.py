"""Playwright coverage of the standalone report. No external requests or model calls."""
import json
import os
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import research

URL = "https://overlap.test/"


def make(count, labels, minimum):
    labels_in = ["S" + str(10 ** 38 + i) for i in range(count)]
    data = {"question": "PRIVATE", "sources": [
        {"title": "PRIVATE", "scope": "user excerpt", "text": "PRIVATE",
         "doi": "10.0000/ex-" + str(i), "id": ref}
        for i, ref in enumerate(labels_in)
    ]}
    answers = {name: {"draft": "PRIVATE " + " ".join("[" + k + "]" for idx, k in enumerate(labels_in) if idx % 3 != pos),
                      "peer_review": "PRIVATE"}
               for pos, name in enumerate(("deepseek", "kimi"))}
    if not count:
        data["sources"].append({"title": "PRIVATE", "scope": "metadata only", "text": "", "doi": "", "id": "S1"})
        answers["kimi"]["draft"] = "PRIVATE [S1]"
    audit = research.overlap(data, answers, minimum, 1, True)
    raw = research.overlap_page(audit, labels)
    assert b"PRIVATE" not in raw and b"10.0000" not in raw
    return raw


def layout(page):
    for width in (320, 375, 540, 720, 900, 1200):
        page.set_viewport_size({"width": width, "height": 890})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), width
        assert page.evaluate("""Array.from(document.querySelectorAll('td,button,table,header,section')).every(
            el=>el.scrollWidth<=el.clientWidth+1)"""), width


def main():
    engine = os.getenv("TEST_ENGINE", "chromium")
    assert engine in ("chromium", "firefox", "webkit")
    samples = [(ROOT / "examples/overlap.html").read_bytes(),
               make(12, True, 6), make(8, False, 5), make(0, False, 1), make(8, False, 4)]
    errors = []

    def serve(route):
        if route.request.url == URL:
            return route.fulfill(body=raw, content_type="text/html; charset=utf-8")
        errors.append("network request")
        route.abort()

    with sync_playwright() as pw:
        b = getattr(pw, engine).launch(executable_path=os.getenv(engine.upper() + "_PATH") or None)
        for i, raw in enumerate(samples):
            context = b.new_context(color_scheme="dark" if i % 2 else "light", offline=engine == "chromium")
            context.route("**/*", serve)
            page = context.new_page()
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.set_default_timeout(9000)
            page.goto(URL + ("#zh" if i % 2 else "#en"))
            get = page.locator
            expect(get("#rows tr")).to_have_count((3, 12, 8, 0, 8)[i])
            layout(page)
            get("#lang").click()
            layout(page)
            get("#lang").click()
            if i == 0:
                expect(get("#scope")).to_contain_text("Handwritten")
                expect(get("#a")).to_have_text("2 of 2")
                get("#rows tr").nth(1).locator("button").click()
                expect(get("#state")).to_have_text("DeepSeek below the minimum")
                expect(get("#b")).to_have_text("2 of 2")
                get("#smallest").click()
                expect(get("tr.off")).to_have_count(1)
                expect(get("tr.off")).to_contain_text("S1")
                expect(get("tr.off")).to_contain_text("S4")
                expect(get("#a")).to_have_text("1 of 2")
                expect(get("#b")).to_have_text("1 of 2")
                def capture(lang):
                    if os.getenv("CAPTURE_DOCS") == "1" and engine == "chromium":
                        page.set_viewport_size({"width": 1080, "height": 940})
                        bottom = int(get(".sheet").bounding_box()["y"] + get(".sheet").bounding_box()["height"])
                        page.screenshot(path=ROOT / ("examples/overlap-" + lang + ".png"),
                                        clip={"x": 0, "y": 0, "width": 1080, "height": bottom+16})

                capture("en")
                get("#lang").click()
                capture("zh")
                expect(get("#state")).to_contain_text("两份都低于下限")
                get("#reset").click()
                expect(get("#rows tr.off")).to_have_count(0)
                expect(get("#state")).to_contain_text("两份都达到下限")
            elif i in (1, 2):
                data = json.loads(get("#snapshot").text_content())
                assert (data["first"], data["ways"]) == ((3, 4) if i == 1 else (1, 2))
                get("#smallest").focus()
                page.keyboard.press("Enter")
                expect(get("tr.off")).to_have_count(data["first"])
                one = get("tr.off th").all_inner_texts()
                page.keyboard.press("Enter")
                expect(get("tr.off")).to_have_count(data["first"])
                assert get("tr.off th").all_inner_texts() != one
                layout(page)
            elif i == 4:
                data = json.loads(get("#snapshot").text_content())
                assert (data["first"], data["ways"]) == (2, 1)
                get("#smallest").click()
                expect(get("tr.off")).to_have_count(2)
                expect(get("#state")).to_have_text("Both below the minimum")
            else:
                expect(get("#warning")).to_be_visible()
                expect(get("#smallest")).to_be_disabled()
                expect(get("#reset")).to_be_disabled()
            assert not errors, errors
            context.close()
        print(engine, "two languages, all layouts, example, long labels, hidden labels and empty evidence passed")
        b.close()


if __name__ == "__main__":
    main()

"""Behavioral checks for local DOI overlap. All records are handwritten fixtures."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import research

EXAMPLE = Path(__file__).with_name("example-overlap.json")


def example():
    return research.read_file(EXAMPLE)


def run_cli(*args):
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with patch("research.json_request", side_effect=AssertionError("Network")), \
            patch("research.os.getenv", side_effect=AssertionError("Credentials")), \
            patch("sys.argv", ["research.py", "overlap", *map(str, args)]), \
            redirect_stdout(out), redirect_stderr(err):
        try:
            research.main()
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


class OverlapTests(unittest.TestCase):
    def setUp(self):
        self.case = example()
        self.answers = self.case["responses"]
        self.a = self.answers["deepseek"]
        self.b = self.answers["kimi"]
        self.refs = self.case["sources"]

    def audit(self, **kw):
        return research.overlap(self.case, self.answers, **kw)

    def test_overlapping_dois_without_overlapping_labels(self):
        self.assertFalse(research.needs_attention(research.replay(self.case, self.answers)))
        r = self.audit(minimum=2, labels=True)
        self.assertEqual((r["distinct_dois"], r["shared_dois"]), (3, 1))
        self.assertEqual((r["smallest_joint_drop"], r["minimum_choices"]), (1, 1))
        self.assertEqual(r["loss_table"][1], {
            "removed": 1, "choices": 3, "both_below": 1,
            "only_deepseek_below": 1, "only_kimi_below": 1, "neither_below": 0,
        })
        self.assertEqual([g["labels"] for g in r["groups"] if g["in_every_minimum"]], [["S1", "S4"]])
        self.assertEqual(r["example_remaining"], {"deepseek": 1, "kimi": 1})
        self.assertTrue(r["needs_attention"])
        self.assertFalse(r["below_minimum_at_start"])

    def test_disjoint_dois_and_duplicate_titles(self):
        self.refs[-1]["doi"] = "10.0000/other"
        r = self.audit(minimum=2, labels=True)
        self.assertEqual((r["shared_dois"], r["smallest_joint_drop"]), (0, 2))
        self.assertEqual((r["minimum_choices"], r["in_every_minimum"], r["in_any_minimum"]), (4, 0, 4))
        self.assertFalse(r["needs_attention"])
        self.assertTrue(self.audit(minimum=2, drop=2)["both_below_within_budget"])

    def test_duplicate_labels_and_different_excerpts_dont_multiply_one_doi(self):
        self.a["draft"] = "Another reading [S1] [S1] [S4]"
        r = self.audit(labels=True)
        self.assertEqual((r["deepseek"]["counted_labels"], r["deepseek"]["distinct_dois"]), (2, 1))
        self.assertEqual(r["groups"][0]["deepseek"], ["S1", "S4"])
        self.assertEqual(r["groups"][0]["kimi"], ["S4"])
        self.assertEqual(r["smallest_joint_drop"], 2)
        self.assertFalse(r["needs_attention"])

    def test_normalization_and_ambiguous_links(self):
        for s in ["10.1234/HELLO(7)/s:3", " \nDoi: 10.1234/Hello(7)/S:3  ",
                  "HTTP://DX.DOI.ORG/10.1234/hello(7)/s:3", "https://doi.org/10.1234/HEllo(7)/S:3"]:
            self.assertEqual(research.doi_key(s), "10.1234/hello(7)/s:3")
        for invalid in ["https://example.org/10.1234/abc", "10.123/a", "10.1234/a?key=1",
                        "10.1234/A#b", "10.1234/A B", "10.1234/%41", "10.1234/", "10.1234/α",
                        "10.1234/" + "1" * 505, "10.1234/a\x00"]:
            self.assertIsNone(research.doi_key(invalid))

    def test_missing_doi_and_metadata_do_not_inherit_another_excerpt(self):
        self.refs[0].update(scope="metadata only", text="")
        self.refs[1]["doi"] = ""
        self.a["draft"] += " [S97] [S97] [Study] [S2,S3] [S4"
        r = self.audit(drop=0)
        self.assertEqual(r["deepseek"]["metadata_labels"], 1)
        self.assertEqual(r["deepseek"]["no_usable_doi"], 1)
        self.assertEqual(r["deepseek"]["unknown_labels"], 2)
        self.assertEqual(r["deepseek"]["unsupported_openings"], 2)
        self.assertEqual(r["deepseek"]["distinct_dois"], 0)
        self.assertEqual(r["shared_dois"], 0)
        self.assertTrue(r["unresolved_citations"])
        self.assertTrue(r["below_minimum_at_start"])
        self.assertFalse(r["both_below_within_budget"])
        self.assertTrue(r["needs_attention"])

    def test_no_sources_is_one_zero_cost_choice(self):
        self.a["draft"] = self.b["draft"] = "No references."
        r = self.audit(drop=12, labels=True)
        self.assertEqual(r["groups"], [])
        self.assertEqual(r["smallest_joint_drop"], 0)
        self.assertEqual(r["minimum_choices"], 1)
        self.assertEqual(len(r["loss_table"]), 1)
        self.assertTrue(r["needs_attention"])

    def test_no_favorable_result_from_ignoring_unknown_or_grouped_ids(self):
        self.a["draft"] += " [S99999] [S1, S2]"
        r = self.audit(drop=0)
        self.assertFalse(r["below_minimum_at_start"])
        self.assertFalse(r["both_below_within_budget"])
        self.assertTrue(r["needs_attention"])

    def test_orders_critique_citations_and_old_scores_cannot_change_counts(self):
        expected = self.audit(labels=True, minimum=2)
        self.a["draft_ids"] = {"cited_ids": ["S90"], "no_citations": True}
        self.b["peer_review"] = "I cite different work here. [S1][S9]"
        self.b["draft"] = "Reversed. [S4][S3]"
        self.refs.reverse()
        self.assertEqual(self.audit(labels=True, minimum=2), expected)

    def test_rejects_mixed_sources_and_off_by_one_bounds(self):
        for answers in (deepcopy(self.case), dict(self.answers, sources=self.refs, question="Other?")):
            answers["question"] = "Other?"
            with self.assertRaises(ValueError):
                research.overlap(self.case, answers)
        for kw in [dict(minimum=0), dict(minimum=True), dict(minimum=13), dict(drop=13), dict(drop=-1)]:
            with self.assertRaises(ValueError):
                self.audit(**kw)
        self.refs.append(self.refs[0])
        with self.assertRaises(ValueError):
            self.audit()

    def test_default_report_carries_no_input_text_or_labels(self):
        self.a["draft"] += " [PRIVATE_key]"
        self.refs[0]["text"] = "PRIVATE_FRESH_RESULT"
        for verbose in (False, True):
            r = self.audit(labels=verbose)
            outputs = json.dumps(r) + research.overlap_text(r) + research.overlap_text(r, True)
            for token in ["PRIVATE", "10.0000", "calibration", "baseline", "exposure times", "filter"]:
                self.assertNotIn(token, outputs)
            self.assertEqual("S1" in outputs, verbose)

    def test_saved_review_and_separate_files_produce_identical_reports(self):
        code, output, err = run_cli(EXAMPLE, "--minimum", "2", "--check")
        self.assertEqual((code, err), (1, ""))
        self.assertTrue(json.loads(output)["needs_attention"])
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "answers"
            p.write_text(json.dumps(self.answers))
            self.assertEqual(run_cli(EXAMPLE, p, "--minimum", "2"), (0, output, ""))
        self.assertEqual(run_cli(EXAMPLE, "--check")[0], 0)
        self.assertEqual(run_cli(EXAMPLE, "--minimum", "2", "--drop", "0", "--check")[0], 0)
        self.assertIn("(S1, S4)", run_cli(EXAMPLE, "--labels", "--text", "--minimum", "2")[1])
        self.assertIn("移除", run_cli(EXAMPLE, "--zh")[1])

    def test_generated_sample_matches_and_rebuilding_never_clobbers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.html"
            args = [EXAMPLE, "--minimum", 2, "--labels", "--html", path]
            self.assertEqual(run_cli(*args, "--check")[0], 1)
            self.assertEqual(path.read_bytes(), (EXAMPLE.parent / "examples/overlap.html").read_bytes())
            path.write_bytes(b"keep")
            code, out, err = run_cli(*args)
            self.assertEqual((code, out), (2, ""))
            self.assertIn("already exists", err)
            self.assertEqual(path.read_bytes(), b"keep")
            self.assertEqual(run_cli(EXAMPLE, "--html", path.with_suffix(".json"))[0], 2)

    def test_anonymous_html_and_json_disclose_no_source_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.html"
            bad = Path(tmp) / "input.json"
            self.a["draft"] += " [PRIVATE_note] </script><script>alert('PRIVATE')</script>"
            self.case["question"] = "PRIVATE"
            self.refs[0].update(text="PRIVATE title", title="PRIVATE <input>")
            bad.write_text(json.dumps(self.case))
            code, out, err = run_cli(bad, "--html", path)
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(json.loads(out), self.audit())
            html = path.read_text(encoding="utf-8")
            for token in ["PRIVATE", "S1", "S4", "10.0000", "Classroom notes", "baseline readings"]:
                self.assertNotIn(token, html + out)
            self.assertIn("default-src 'none'", html)
            self.assertNotIn("<script src", html)
            self.assertNotIn("<!--INSERT-REPORT-DATA-->", html)
            self.assertFalse(any(api in html for api in (".innerHTML", "localStorage", "fetch(")))

    def test_html_rejects_unvalidated_labels(self):
        data = self.audit(labels=True)
        data["groups"][0]["deepseek"].append("</script>")
        with self.assertRaisesRegex(ValueError, "source label"):
            research.overlap_page(data, labels=True)

    def test_bad_inputs_and_missing_files_do_not_print_private_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "PRIVATE-record"
            for raw in (None, b'{"private": 0, "private": 1}', b"\xff", b"z" * 4_000_001, b"{}"):
                if raw is not None:
                    path.write_bytes(raw)
                code, out, err = run_cli(path)
                self.assertEqual((code, out), (2, ""))
                self.assertNotIn("PRIVATE", err)
                self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()

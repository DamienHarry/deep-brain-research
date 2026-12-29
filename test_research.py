import json
import unittest
from pathlib import Path
from research import build_pack, citation_check, paired_review, validate, plan, replay, needs_attention, read_file

class WorkflowTests(unittest.TestCase):
    def test_two_drafts_two_cross_reviews(self):
        pack = json.loads(Path(__file__).with_name("example.json").read_text())
        def fake(provider, prompt):
            return (provider + " reviews " + prompt["draft"]) if "draft" in prompt else provider + " draft [S1]"
        reports = paired_review(pack, fake)
        self.assertIn("kimi draft", reports["deepseek"]["peer_review"])
        self.assertIn("deepseek draft", reports["kimi"]["peer_review"])
        self.assertEqual(citation_check("[S99]", {"S1"})["unknown_ids"], ["S99"])
    def test_metadata_and_deduplication(self):
        items=[{"title":["Paper"],"DOI":"10.1/A"},{"title":["Duplicate"],"DOI":"10.1/a"}]
        pack=build_pack("Question?",items)
        self.assertEqual(validate(pack),{"S1"})
        self.assertEqual(pack["sources"][0]["scope"],"metadata only")
        pack["sources"] *= 2
        with self.assertRaises(ValueError):
            validate(pack)

    def fixture(self):
        return tuple(read_file(Path(__file__).with_name(name)) for name in ("example.json","example-answers.json"))

    def test_extra_notebook_fields_do_not_reach_the_four_request_payloads(self):
        pack, _ = self.fixture()
        pack["hidden"] = "PRIVATE_NOTE"
        pack["sources"][0]["local_path"] = "PRIVATE_PATH"
        calls = []
        def fake(provider,prompt):
            calls.append((provider,prompt))
            return "checked [S1]"
        paired_review(pack, fake)
        self.assertEqual(len(calls),4)
        self.assertNotIn("PRIVATE",json.dumps(calls))
        result = plan(pack)
        self.assertEqual(result["requests_sent"],0)
        self.assertEqual(result["scope_counts"]["user excerpt"],2)
        self.assertNotIn(pack["question"],json.dumps(result))
        self.assertNotIn("PRIVATE",json.dumps(result))

    def test_replay_uses_text_even_if_saved_citation_results_are_stale(self):
        pack, answers = self.fixture()
        response = replay(pack, answers)
        self.assertEqual(response["kimi"]["draft_ids"]["unknown_ids"],["S9"])
        self.assertTrue(needs_attention(response))
        response["kimi"]["draft_ids"] = {"unknown_ids":[]}
        reviewed = {**pack, "responses":response}
        self.assertTrue(needs_attention(replay(pack,reviewed)))
        reviewed["question"] = "Different?"
        with self.assertRaisesRegex(ValueError, "different"):
            replay(pack, reviewed)

    def test_separate_empty_unknown_and_metadata_only(self):
        pack, answers = self.fixture()
        pack["sources"][1].update(scope="metadata only",text="")
        item = replay(pack, answers)["kimi"]["draft_ids"]
        self.assertEqual(item["with_excerpt"],["S1"])
        self.assertEqual(item["metadata_only"],["S2"])
        self.assertEqual(item["unknown_ids"],["S9"])
        for response in answers.values():
            response.update(draft="yes [S1]",peer_review="uncited")
        self.assertTrue(needs_attention(replay(pack, answers)))
        for response in answers.values():
            response["peer_review"] = "checked [S1]"
        self.assertFalse(needs_attention(replay(pack,answers)))

    def test_replay_and_plan_never_contact_provider_or_crossref(self):
        import io
        from contextlib import redirect_stdout
        from unittest.mock import patch
        import research
        pack = str(Path(__file__).with_name("example.json"))
        answers = str(Path(__file__).with_name("example-answers.json"))
        with patch("research.json_request", side_effect=AssertionError("network")):
            for args in [["plan",pack],["replay",pack,answers],["replay",pack,answers,"--check"]]:
                out=io.StringIO()
                with patch("sys.argv",["research.py",*args]),redirect_stdout(out):
                    if "--check" in args:
                        with self.assertRaises(SystemExit) as caught:
                            research.main()
                        self.assertEqual(caught.exception.code,1)
                    else:
                        research.main()
                self.assertIsInstance(json.loads(out.getvalue()),dict)

    def test_duplicate_keys_nonfinite_constants_and_bad_crossref_items(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"broken.json"
            for text in ['{"x":1,"x":2}', '{"a":NaN}', '{"a":1e999}']:
                p.write_text(text)
                with self.assertRaises(ValueError):
                    read_file(p)
        items = [None,{},{"DOI":"10.0/x","title":"wrong"},
                 {"DOI":"10.0/x","title":["Work"],"abstract":"<p>Some <i>usable</i> text</p>"}]
        self.assertEqual(build_pack("q",items)["sources"][0]["text"],"Some usable text")

if __name__=="__main__":
    unittest.main()

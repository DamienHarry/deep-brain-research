import json
import unittest
from pathlib import Path
from research import build_pack, citation_check, paired_review, validate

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
if __name__=="__main__":
    unittest.main()

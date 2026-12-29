# Deep Brain Research

Find papers through Crossref, inspect exactly what evidence is available, then optionally ask DeepSeek and Kimi to write independent drafts and critique each other.

物理文献检索、证据清单与双模型互审。示例可以离线运行。

## Test a saved review offline

Python 3.8+ and the standard library are enough. Both files below are
handwritten teaching fixtures. The provider names identify the expected
fields. Neither provider generated these examples.

```sh
python research.py plan example.json
python research.py replay example.json example-answers.json --check
```

The plan reports zero requests sent, a possible four-call review, the host
names, the fields each provider would receive and counts by evidence scope.
It reads no API credentials. It does not estimate token counts or cost.

Replay recomputes citation labels from the text. The second draft cites
missing source `S9`, so the example prints the report and exits **1**.
Each draft and critique separates IDs with excerpts, metadata-only records,
unknown IDs and no citations. Any of the last three conditions triggers
`--check`. This is a review queue, not a verdict about scientific support.
A valid replay exits 0 by default. Bad plan or replay input exits 2.

Use a file like [example-answers.json](example-answers.json), or an existing
review with matching question and sources. The report includes full text.
Keep it private. [Source Shelf](https://github.com/DamienHarry/source-shelf-browser)
can create an evidence file from selected notes.

### Follow one claim into the source text

With [PaperTrail Bridge](https://github.com/DamienHarry/papertrail-bridge) and
[Duet Evidence](https://github.com/DamienHarry/duet-evidence) in sibling folders,
use a fresh filename and output directory.

```sh
python research.py replay example.json example-answers.json > saved-review.json
python ../papertrail-bridge/bridge.py saved-review.json review-pair --both
python ../duet-evidence/duet.py review-pair/packet.json --replay review-pair/replay.json --inventory review-pair/inventory.json --counts-only --check
```

Duet additionally finds an unmatched quote in the second draft. Repeat with
`critique.json` in place of `replay.json` to check the critiques separately.

## Search and inspect

```sh
python research.py inspect example.json
python -m unittest -v test_research
python research.py search "double slit interference visibility" --limit 5 > evidence.json
python research.py inspect evidence.json
```

The first two commands are offline. Search sends the query to Crossref and returns deposited bibliographic metadata and abstracts when available. You can add short excerpts you are entitled to use and label them `user excerpt`. The bundled optics notes are illustrative, with no invented papers or DOIs.

## Live peer review

Set `DEEPSEEK_API_KEY`, `DEEPSEEK_MODEL`, `KIMI_API_KEY`, and `KIMI_MODEL` in the environment, using model IDs available to your accounts. Run `python research.py review evidence.json > review.json`. This sends the question and evidence to both providers and each draft to the other provider in four potentially billable requests. The Kimi endpoint is its international Moonshot API. No credentials belong in the evidence file.

Only the question and the five documented fields per source are included in the evidence sent to the providers. Extra local fields are dropped. `plan` shows those field names. Use UTF-8 JSON up to 4 MB per file and an evidence packet up to 90,000 characters. Duplicate keys are rejected.

The report retains both drafts, both critiques, the source inventory and model IDs. ID checks flag unknown references and uncited responses. An existing ID alone cannot establish that a claim follows from the cited text. A failed live run returns an error and can still incur charges for requests that succeeded.

This is an application integrating independently hosted models. It distributes no model weights. [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) · [DeepSeek](https://api-docs.deepseek.com/) · [Kimi](https://platform.kimi.ai/docs/get-your-api-key)

## License

[MIT](./LICENSE).

## Project history

[Original project files and history](https://github.com/DamienHarry/DamienHarry/tree/c6c83db4aa981607a092350eeecd2d77cecf84d5/projects/deep-brain-research).

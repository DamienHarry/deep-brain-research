# How the overlap check works

[Try the labeled example](https://damienharry.github.io/DamienHarry/projects/deep-brain-research/examples/overlap.html#en) · [Sample review](example-overlap.json) · [中文指南](README.zh-CN.md)

## Count the sources that can disappear together

For each of the two drafts, start with a set of distinct DOI keys. Count how many remain after removing the same group or groups from both sets. Mark a draft below its minimum when the remaining count is strictly smaller than the requested minimum. The default minimum is one. The example uses two.

In [the teaching review](example-overlap.json), the first draft cites S1 and S2. The other cites S3 and S4. The labels never coincide. S1 and S4 refer to two excerpts with the same DOI key. Removing that one key leaves both drafts with one. Removing S2 only affects the first draft. Removing S3 only affects the second.

```sh
python research.py overlap example-overlap.json --minimum 2 --drop 1 --check --text
```

This prints a report, then exits 1. Try `--drop 0`. Both drafts meet the threshold before any removals, so it exits 0. To see different sources with identical titles, give S4 a different fictional key in a private copy. The smallest joint removal then has two groups, one from either side. There are four ways to do it.

## Use a saved review

Pass a saved review from `review` or `replay`, or provide an evidence packet followed by a pair of answers. The JSON loader rejects duplicate keys. Both drafts and both peer reviews must be present. A saved question and sources, when provided, must match the packet. The check ignores old scores and reads the draft text again. Peer critiques are excluded from these counts because each critic has seen the other draft.

```sh
python research.py overlap saved-review.json --minimum 2 --drop 1
python research.py overlap evidence.json answers.json --labels --text
python research.py overlap saved-review.json --html overlap.html
```

- `--minimum N` accepts 1–12 DOI groups per draft. `--drop K` accepts 0–12 removals. It defaults to 1 and sets the budget for the check. The full JSON table always covers every size.
- `--check` exits 1 if either draft starts below the minimum, if some choice of up to K removals puts **both** below, or if the check flags an unresolved citation. One draft falling short only after removal does not by itself fail this joint test.
- A valid report normally exits 0. Invalid input or an output error exits 2. An HTML report is still written when `--check` exits 1. Pick a new filename ending in `.html`. The command refuses to replace an existing file.
- `--text` prints a short report. `--zh` prints it in Chinese. The default stdout format is JSON.

### Which citations count?

Only exact bracketed labels such as `[S1]` and `[S3]` can contribute to a DOI group. Put a separate pair of brackets around each ID. Repetition does not add votes. The literal scanner also sees matching text in code blocks and quotations. It does not interpret natural language, distinguish a disputed finding, or assign citations to claims.

Missing labels, metadata-only references and excerpts without a usable DOI do not contribute. An opening such as `[S1, S2]` or an unfinished `[S2` raises the unsupported opening count. This is a limited warning for bracketed S numbers. Unbracketed references and other citation styles can go unseen. Audit the original drafts before relying on totals.

The offline matcher trims outside whitespace, accepts `doi:` or a direct HTTP(S) link on `doi.org` or `dx.doi.org`, and folds ASCII case. A supported key has a `10.` prefix, 4–9 digits, a slash and a nonempty suffix of ASCII letters, digits or `._;()/+:~-`. The key is limited to 512 characters. It preserves suffix punctuation. It skips URL queries, fragments, percent escapes, non-ASCII names and other shapes outside this subset. Some valid DOIs therefore need a manual check. It never contacts a resolver. Similar titles, authors, content or dates cannot join two keys.

## Read the JSON

The schema identifier is `research.draft-overlap.v1`.

| Field | Meaning |
| --- | --- |
| `deepseek`, `kimi` | Unique cited labels, omitted labels by reason, unsupported openings, counted labels and distinct DOI keys per draft. |
| `distinct_dois`, `shared_dois` | Size of the union and intersection of the two key sets. |
| `loss_table` | One row per removal size. The counts partition all choices into both below, only one side below or neither below. |
| `smallest_joint_drop` | Minimum number of distinct keys whose joint removal puts both drafts below the minimum. Zero when both start below it. |
| `minimum_choices` | Number of distinct sets of that minimum size that work. |
| `in_every_minimum`, `in_any_minimum` | Sizes of the intersection and union of those minimum sets. |
| `unresolved_citations` | At least one draft includes an unknown label, metadata-only citation, no usable DOI for an excerpt, or an unsupported opening. |
| `below_minimum_at_start`, `both_below_within_budget` | Separate flags for the baseline and the joint loss test. |
| `needs_attention` | True when any of the three warning flags is set. |
| `groups`, `example_remaining` | Optional `--labels` fields. Each group shows cited aliases, participation in smallest sets, and one reproducible removal choice with remaining counts. |

With at most 12 sources the checker can visit every subset, including the empty set, in at most 4,096 trials per run. Each choice counts once. The fractions describe combinations. They cannot estimate the probability of paper withdrawal.

## What is safe to share?

The output omits questions, draft text, excerpts, titles, DOI strings, paths and credentials. By default it omits label strings as well. An HTML report retains counts for each group and both sides, so the dependence pattern is visible. `--labels` reveals the S labels as well. A complete saved review with `"teaching_example": true` is labeled as a handwritten example. Inspect reports before sharing. Keep the input files private.

Different DOI keys may represent versions of one paper or analyses of the same measurements. Conversely, a single key can cover several experiments. Nothing here establishes independent replication, consensus, faithful quotation or scientific validity.

## Reproduce the checks

```sh
python -B -m unittest -v
python -B examples/check_overlap.py
```

The [independent check](examples/check_overlap.py) counts selections by the sizes of three pools using binomial coefficients. It checks every pair of set sizes and overlap through 12 keys for each threshold from 1 to 12. It also verifies the smallest sizes, the witnesses and their uniqueness. The example report must match a new build byte for byte. Use Python 3.8+ without `-O`.

Optional UI tests use Python Playwright with a matching browser. Run `python -B examples/browser_check.py` and set `TEST_ENGINE` to `chromium`, `firefox` or `webkit`. The test serves only local report bytes. It checks six widths, both languages, long IDs, missing evidence and cycling through equally small choices. Set `CAPTURE_DOCS=1` only when refreshing the Chromium screenshots.

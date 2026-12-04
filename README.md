# Deep Brain Research

Find papers through Crossref, inspect exactly what evidence is available, then optionally ask DeepSeek and Kimi to write independent drafts and critique each other.

物理文献检索、证据清单与双模型互审。示例可以离线运行。

## Run with Python 3.8+

```sh
python research.py inspect example.json
python -m unittest -v test_research
python research.py search "double slit interference visibility" --limit 5 > evidence.json
python research.py inspect evidence.json
```

Review the evidence file. Search returns deposited bibliographic metadata and abstracts when available. You can add short excerpts you are entitled to use and label them `user excerpt`. The bundled optics notes are illustrative, with no invented papers or DOIs.

## Live peer review

Set `DEEPSEEK_API_KEY`, `DEEPSEEK_MODEL`, `KIMI_API_KEY`, and `KIMI_MODEL` in the environment, using model IDs available to your accounts. Run `python research.py review evidence.json > review.json`. This sends the question and evidence to both providers and each draft to the other provider in four potentially billable requests. The Kimi endpoint is its international Moonshot API. No credentials belong in the evidence file.

The report retains both drafts, both critiques, the source inventory and model IDs. ID checks flag unknown references and uncited responses. An existing ID alone cannot establish that a claim follows from the cited text. A failed live run returns an error and can still incur charges for requests that succeeded.

This is an application integrating independently hosted models. It distributes no model weights. [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) · [DeepSeek](https://api-docs.deepseek.com/) · [Kimi](https://platform.kimi.ai/docs/get-your-api-key)

## License

[MIT](./LICENSE).

## Project history

[Original project files and history](https://github.com/DamienHarry/DamienHarry/tree/c6c83db4aa981607a092350eeecd2d77cecf84d5/projects/deep-brain-research).

# Published Results

This directory intentionally starts empty of benchmark claims (no invented placeholder numbers).

Submit real measurement JSON files matching `schema/result-v1.json`, then rebuild `results/index.json` with:

```bash
python scripts/build_results_index.py
```

Lookups match `(content_hash, model, agent_version)`. Community submissions are labeled `community-unverified` unless marked `maintainer-run`.

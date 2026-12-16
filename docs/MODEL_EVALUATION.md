# Original seed-42 experiment

From backend run python experiment.py after seeding. The experiment recalculates default scores before joining labels by journal ID. It compares descending amount with descending points. Ties use descending database entry ID to match the explorer. Seed 42 contains 1,318 injected examples in 50,000 journals (2.636%). No learned parameters or held-out validation were used.

|Ranking|Average precision|ROC AUC|Hits at 100|Hits at 500|Hits at 1,000|
|---|---:|---:|---:|---:|---:|
|Amount|0.12117|0.56422|89|142|150|
|Rules|0.41057|0.93925|74|306|448|

|Minimum|Review count|TP|FP|FN|Precision|Recall|F1|
|---:|---:|---:|---:|---:|---:|---:|---:|
|10|11313|1201|10112|117|.1062|.9112|.1902|
|20|2796|919|1877|399|.3287|.6973|.4468|
|30|1633|704|929|614|.4311|.5341|.4771|
|40|1020|449|571|869|.4402|.3407|.3841|
|50|243|199|44|1119|.8189|.1510|.2550|

For 100 slots the amount baseline recovers more labels, reflecting deliberately amplified amounts. At 500 slots the composite recovers 61.2% precision versus 28.4%. At 40 points it recovers 151 self-approval examples but zero weekend injections. Review capacity and scenario coverage both matter. At an assumed 15 minutes each, 1,020 reviews would take 255 hours.

An unlabeled original of a duplicate can legitimately merit review. FP here means unlabeled selection. Synthetic labels encode design choices, with related examples and rules sharing assumptions. Performance cannot be extrapolated to real misstatements. Preserve an independent future holdout and compare multiple seeds before tuning weights.

## Repeated experiments

Run `python validation.py --start 100 --seeds 10 --n 3000 --rate 0.025` from backend. This replaces evaluation.json.gz, the compressed synthetic research archive read by the Evaluation tab. Preserve the existing file to compare runs. The timestamp changes on replay. The archive contains all split-level rankings, curves, budgets, thresholds, scenario recovery, overlaps, counts and holdout summaries. See the [1.1 report](MILESTONE_1_1.md) and [metric definitions](STATISTICAL_METHODOLOGY.md).

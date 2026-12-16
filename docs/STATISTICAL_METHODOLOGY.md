# Peer statistics

Use total debits to measure magnitude once. Group by first debit in sequence, preserving a simple reproducible peer definition. For each account and the whole batch compute sample counts, median, interquartile range and 95th percentile using NumPy linear interpolation. Monthly volume counts accounting dates. Account set frequencies ignore ordering and duplicate codes.

For skewed USD amounts compute x = ln(1 + dollars). The robust score is 0.67449 times (x minus median x) divided by median absolute deviation from median x. A log transform reduces domination by the largest observations. The median resists isolated extremes better than a mean. Skip the test below 30 peers or when MAD is at most 1e-9. The upper tail alone is evaluated. The policy does not estimate statistical significance.

The evaluated journal contributes to its own reference population. These descriptive batch statistics use contemporaneous activity, limiting prospective interpretation. Add prior-period peers, directional account sets and stratified comparisons before continuous monitoring.

## Monthly holdouts

The 1.1 experiment freezes account-by-kind peers, combination frequencies and user shares from January. Duplicate comparisons stay within a single completed extract. The legacy comparator uses its contemporaneous batch. Live runs also use in-batch peers. These are retrospective batch tests. Previous links provide reversal context only. For percentile ranking use the empirical fraction at or below the observed amount. Missing or small groups score zero. Robust ranking uses signed log MAD z and zero for degenerate dispersion. Such defaults affect comparisons, especially in small groups.

Average precision uses recall increments and tied score thresholds. AUC uses score ordering. At K, rank descending with the same seeded random tie permutation across methods. Precision is hits divided by reviewed, recall is hits divided by labeled entries, lift is precision divided by prevalence, F1 is twice hits divided by reviewed plus labeled, and FPR is unlabeled selections divided by all unlabeled entries. Zero selections yield zero precision. Each entry counts once. Scenario recovery conditions on membership in each label, allowing overlap. Pair counts count shared hits. Spearman correlation compares legacy and modern ranks within a population. Variability across seeds describes simulation behavior. No real-world confidence interval is inferred.

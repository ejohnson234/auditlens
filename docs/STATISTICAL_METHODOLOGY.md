# Peer statistics

Use total debits to measure magnitude once. Group by first debit in sequence, preserving a simple reproducible peer definition. For each account and the whole batch compute sample counts, median, interquartile range and 95th percentile using NumPy linear interpolation. Monthly volume counts accounting dates. Account set frequencies ignore ordering and duplicate codes.

For skewed USD amounts compute x = ln(1 + dollars). The robust score is 0.67449 times (x minus median x) divided by median absolute deviation from median x. A log transform reduces domination by the largest observations. The median resists isolated extremes better than a mean. Skip the test below 30 peers or when MAD is at most 1e-9. The upper tail alone is evaluated. The policy does not estimate statistical significance.

The evaluated journal contributes to its own reference population. These descriptive batch statistics use contemporaneous activity, limiting prospective interpretation. Add prior-period peers, directional account sets and stratified comparisons before continuous monitoring.

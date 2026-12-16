# Entry policy 1.0

Each indicator fires at most once per entry. The policy sums points and caps at 100. Zero weight preserves an observation. Scores of 40 or above enter the high-priority count. A flagged entry has at least one observation regardless of points. The threshold is illustrative. These scores prioritize review and have no probability interpretation.

|ID|Default test and points|Reason and limitation|
|---|---|---|
|R001|Saturday or Sunday posting, 8|Reduced staffing may change supervision. Retail operates weekends.|
|R002|Posting before 08 or from 18 local, 10|Check unusual access. ERP batches can run overnight.|
|R003|First debit account robust log z above 3.5, 30|Large exposure within peers. Compound lines may span activities.|
|R004|Debit total divisible by $1,000, 8|Estimated entries may use round amounts. Contracts can too.|
|R005|Repeated document, account set and cents, 35|Possible repeated submission. Both copies flagged. Legitimate splits can match.|
|R006|Same document and set within 1–100 cents, 24|Small changes can mask repeats. Exclude exact matches. Rounding can explain them.|
|R007|Account set below 0.2% of entries, 15|Unusual routing. New activity may be valid.|
|R008|Manual in final three calendar days, 22|Cutoff sensitivity. Ordinary close routines qualify.|
|R009|Poster below 1% of first debit account peers with at least 30 entries, 14|Unusual assignment. Rotation and leave affect coverage.|
|R010|Manual cash, sales or debt, 18|Management judgment over sensitive balances. Context varies.|
|R011|Manual self-approval or blank approver, 32|Potential segregation issue. External approvals may be absent from export.|

Higher illustrative weights reflect direct authorization and duplication concerns. Timing alone receives fewer points. Weekend and late posting can compound, as can other correlated observations. Only the exact and near match pair is mutually exclusive. No mandatory-review override exists. Retain the exported policy, source and code revision to reproduce a run.

![Journal review](journal.png)

## Entry policy 1.1

R001 and R002 share 12 timing points. R003 and R004 share 55 magnitude points. Account peers are split by manual versus automated posting for R003 and R009. R003 receives up to 50 points, scaled by log MAD z divided by 1.6 times the threshold with saturation at one. R004 uses multiples in functional currency. R005 and R006 share 35 points and group uppercase alphanumeric document references with account sets, sorting by cents within groups. Normalization can conflate punctuation variants. Recurring references can produce false positives. There is no vendor identity or fuzzy narrative comparison.

R007 through R010 share 30 context points. Close routines, reassignment and low-volume combinations can qualify. Check local chart mappings and replace the default sensitive list for each entity. R011 has a 40-point category cap. The R012 category also caps at 40. Contributions consume caps in rule order. A configured mandatory hit raises the score to at least the review threshold, even at zero weight. Default mandatory list is empty. The final ceiling is 100. Points prioritize attention and do not estimate fraud probability.

R012 contributes 35 for one or more exceptions. It compares reversing debits to original credits and vice versa per account, cumulatively in accounting date, posting time and ID order. A supplied previous batch also contributes prior releases. Partial offsets are allowed within capacity by default. Disable allow_partial for a full reversal requirement. Missing originals, self-links, chains, duplicate or excessive offsets, changed manual poster without separate approval, earlier posting and dates outside 0–45 days merit review. Routine next-month releases inside the window can pass. The links summary records amounts, users, days, periods and conditions. Blank reverses means unlinked, so implicit releases cannot be tested. Missing mandatory document fields fail import first.

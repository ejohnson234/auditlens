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

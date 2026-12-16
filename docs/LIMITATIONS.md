# Scope and remaining risks

The engagement covers one fictional FY 2025 USD ledger. It lacks foreign currency, opening balances, fully linked reversals, standalone user and account imports and multi-entity consolidation. The control comparison assumes missing signed balances equal zero. Matching aggregate totals cannot establish every source identity.

A batch stores up to 100 issue details and the full issue count. Parsed observations include valid lines from blocked journals. No records from blocked batches enter the journal tables. Duplicate file detection uses exact bytes within an engagement. Corrected controls for identical bytes need a future revalidation workflow. Malformed file-level requests may fail before batch creation.

Review status is a sequence of decisions for one shared actor per engagement. There is no enforced transition graph, independent sign-off, general event log, attachment storage or finalized audit workpaper. Scoring is deterministic. No continuous monitoring, trained anomaly model, real-world calibration or certified compliance is offered.

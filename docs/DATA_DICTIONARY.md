# USD-2025.1

Provide exactly the following headers, in any order. Each row is one line. Import mappings rename incoming columns to these names. Strings are trimmed, case sensitive and limited to 160 characters. All fields except approver require values.

|Field|Meaning|
|---|---|
|journal|Source text ID unique within batch. Repeat identical header attributes across lines.|
|date|Accounting date YYYY-MM-DD. Month determines FY 2025 period.|
|posted|Local ISO timestamp in 2025 without timezone offset|
|user, approver|Posting and authorization identifiers. Blank approver permitted.|
|kind|Manual or Automated|
|description, document|Event narrative and source document reference|
|sequence|Positive integer up to 200000 unique per journal|
|account|Chart code from simulate.accounts returned by GET /api/workspace|
|debit, credit|Nonnegative USD, at most eight integer digits and two decimals. One side positive, other zero.|

Monetary inputs become integer cents. Entry amount equals total debits. Source row starts at 2 for the first record after headers and counts CSV records, including multiline records as one. Batch metadata carries the SHA-256 of the exact bytes. Reviews store score ID, actor, creation timestamp, status and note. Run summary monetary statistics are in cents, except log center and MAD.

Controls JSON requires integer entries, lines, debit, credit and a balances object keyed by account. Signed activity equals debit less credit. Missing account totals default to zero. The schedule uses observed less expected. See [sample](../examples/controls.json).

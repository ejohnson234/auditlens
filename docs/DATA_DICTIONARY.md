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

## TB-1.1 monthly contract

Add entity, ledger, currency and period columns to every legacy row. The optional reverses column carries the original journal ID on every line of a reversal and is blank otherwise. All headers within a journal must agree. Supply controls JSON with this shape (an illustrative zero-activity account is shown).

```json
{
  "entity":"East", "ledger":"GL", "currency":"CAD", "period":"2025-05",
  "source":"TB-May", "entries":0, "lines":0,
  "chart":{"1000":{"opening":0,"prior":0,"debit":0,"credit":0,"closing":0}}
}
```

The chart defines permitted local account codes, including inactive and new accounts. Supply independent prior close, opening, gross debit, gross credit and closing in integer cents. Debit balances are positive and credit balances negative. Calculated close equals opening plus imported debits less imported credits. Difference equals calculated less supplied closing. Missing controls stay null. Missing counts or incomplete account inputs prevent a reconciled population. Contradictions block posting. Whole trial balances must net to zero where all amounts are present. A completely empty file is invalid.

The accounting date must match the calendar month. Fiscal year follows the calendar year. Posting time is local and may differ from the accounting month. USD, CAD, EUR and GBP use two decimal places. Codes and source IDs use 1–32 ASCII letters, digits, dots, underscores or hyphens. Optional previous is the numeric batch ID of the immediately preceding reconciled month within the same engagement, entity, ledger and currency. Its computed close is checked against current opening. New accounts start at zero when linked. Previously nonzero accounts must be carried forward. Journal IDs must be distinct across the linked pair.

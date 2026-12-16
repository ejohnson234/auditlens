# Exchange boundary

The current USD-2025.1 contract accepts flat CSV or one-sheet XLSX and optional JSON controls. See the [field definitions](DATA_DICTIONARY.md), [journal](../examples/ledger.csv) and [control](../examples/controls.json) fixtures. An upstream producer repeats header attributes per line and exports counts and signed balances independently. Preserve leading zeros in text identifiers and convert amounts to integer cents for controls. A column mapping such as {"GL":"account"} translates a source heading.

## Proposed version 2

LedgerLab could supply a manifest with contract version, entity ID, ledger ID, currency, period IDs, timestamps, SHA-256 per file and extraction criteria. Require UTF-8 string keys scoped to entity and ledger, ISO date ranges, stable posting user IDs and exact minor units. Chart records need account ID, name, normal side and effective dates. User records need user ID and optional role. Header records need journal ID, date, period, user, timestamp and optional reversal reference. Lines reference journal and account and carry sequence and debit or credit. Trial balances require opening, activity and closing by period and account, with opening plus signed activity equal to closing.

TaxBridge could use those same source keys with optional book-to-tax adjustment IDs. Validate references, period inclusion, monetary scale and file digests before acceptance. Reject unsupported versions. These are design proposals. No shared database, connector or external repository change is assumed.

TB-1.1 is available alongside USD-2025.1. Use the [monthly shape](DATA_DICTIONARY.md) for one entity, ledger, currency and calendar month per request. A client must retain source provenance and supply the independent manifest. Large charts can exceed HTTP header limits even below the 500-account model limit. The proposed multi-file exchange above remains future work.

# AuditLens 1.1 development report

Branch `feat/auditlens-assurance-validation` builds on `main` at 75fe85e. Implementation 47c211e preserves the original demonstration. This is a partial milestone with working accounting, analytics, identity, review and reporting features. See [remaining scope](LIMITATIONS.md).

## Foundation and accounting

The original FastAPI and SQLAlchemy application retained source files and quarantined invalid batches. React queried versioned scores through Vite. The original SQLite suite passed 20 backend tests and 3 frontend tests. Its main gaps were net-only controls, batch-dependent statistics, one shared reviewer, and a single simulation. The current [architecture and ER diagrams](ARCHITECTURE.md) show how the two additive migrations extend this design.

The monthly contract validates entity, ledger, accounting month, currency and chart membership per line. It compares independent counts and gross amounts even when an entire balanced journal disappears. An account's expected close is compared with opening plus debits less credits, all integer cents. Missing prior or closing information leaves the account unverified. The prior batch option checks continuity. Coverage counts are separate from consolidated financial reporting. The two 51,999-line scoped extracts both reconciled. See [controls](DATA_DICTIONARY.md) and [measurements](PERFORMANCE.md).

R012 tests explicit reversals against account-side capacity, prior releases, timing, approvals, chains and missing references. Smaller releases may cumulatively offset the original. Policy 1.1 separates posting kinds, normalizes document references, scales large-amount contributions and caps correlated rules by category. Policy 1.0 remains executable. See [rule assumptions and exceptions](RISK_SCORING.md).

## Retrospective seed 42

The original checkout reproduced 50,000 entries, 104,201 lines, 17 accounts and 1,318 labels. Debit and credit each totaled $514,522,162.04. At 40 points policy 1.0 selected 1,020 entries, recovered 449 and selected 571 unlabeled entries. Precision was 44.02%, recall 34.07% and F1 38.41%. The previously reported AUC and AP match to rounding. The following rankings use descending entry ID for ties.

|Ranking|ROC AUC|AP|Hits at 100|Hits at 500|Hits at 1,000|
|---|---:|---:|---:|---:|---:|
|Amount|0.56422|0.12117|89|142|150|
|Policy 1.0|0.93925|0.41057|74|306|448|
|Policy 1.1|0.93960|0.44875|92|323|536|

The generator multiplies large injections by 80. Amount ranking therefore concentrates some labels in the extreme tail. The new policy gives larger robust deviations more weight. It outscored amount at 100 on this familiar population. Several changes occurred together, so this is descriptive and cannot identify a single causal improvement. Seed 42 contains no explicit linked reversals.

## Independent synthetic holdouts

Experiment `monthly-100-10-3000-0.025` completed 2026-12-16T17:18:14.969003+00:00. Ten independent series use seed 10s + i for s from 100 to 109 and i from 0 to 4. January supplies 3,002 clean historical entries. February development, March calibration, April validation and May holdout each contain 3,003 entries per series. Each population is generated separately. All copies stay in the originating extract. Policy parameters and the 40-point threshold were fixed. No calibration model or threshold selection used any of these splits. Scores are computed before matching external labels. Equal scores use a shared seeded permutation at fixed budgets.

The modern holdout method uses January reference behavior. The original comparator uses the evaluation batch itself, as it did in Milestone 1. Duplicate checks compare the completed month. Live runs do not automatically use January. Each holdout has one designed duplicate release, plus random injections. Reused templates and intentionally unusual features make this a simulator test. It does not estimate real fraud detection. The 100-entry budget here represents 3.33% of entries versus 0.2% in seed 42.

### Across-seed results

AUC is the mean ROC AUC. The remaining columns summarize average precision using sample standard deviation and empirical percentiles. All individual rule rankings are binary.

|Method|AUC|AP mean|Median|SD|Min|p10|p90|Max|
|---|---|---|---|---|---|---|---|---|
|amount|0.5555|0.1144|0.1173|0.0293|0.0714|0.0722|0.1450|0.1479|
|legacy|0.9212|0.3806|0.4053|0.0589|0.2709|0.2855|0.4314|0.4379|
|modern|0.9249|0.4417|0.4527|0.0436|0.3612|0.3913|0.4807|0.4983|
|percentile|0.4530|0.0473|0.0465|0.0138|0.0253|0.0363|0.0644|0.0731|
|robust|0.5406|0.0927|0.0891|0.0285|0.0472|0.0685|0.1236|0.1372|
|R001|0.6178|0.0419|0.0420|0.0086|0.0293|0.0338|0.0477|0.0599|
|R002|0.5373|0.0267|0.0271|0.0030|0.0223|0.0231|0.0294|0.0324|
|R003|0.5259|0.0643|0.0601|0.0260|0.0319|0.0362|0.0890|0.1180|
|R004|0.4962|0.0238|0.0232|0.0037|0.0185|0.0200|0.0279|0.0290|
|R005|0.5727|0.0976|0.1028|0.0190|0.0593|0.0783|0.1143|0.1253|
|R006|0.5525|0.0754|0.0731|0.0255|0.0359|0.0462|0.1044|0.1219|
|R007|0.5926|0.2043|0.1921|0.0515|0.1233|0.1413|0.2620|0.2625|
|R008|0.5722|0.0488|0.0442|0.0154|0.0275|0.0297|0.0657|0.0749|
|R009|0.5007|0.0248|0.0248|0.0053|0.0190|0.0199|0.0286|0.0370|
|R010|0.6183|0.0432|0.0433|0.0088|0.0306|0.0327|0.0515|0.0585|
|R011|0.5659|0.1522|0.1500|0.0422|0.0979|0.0995|0.2036|0.2155|
|R012|0.5072|0.0375|0.0374|0.0012|0.0362|0.0363|0.0392|0.0394|

### Each holdout

Rank correlation compares the two policies within each holdout.

|Seed|Labeled|Legacy AP|Modern AP|Legacy AUC|Modern AUC|Spearman|
|---|---|---|---|---|---|---|
|1004|83|0.2872|0.3612|0.8877|0.9054|0.9960|
|1014|77|0.4109|0.4788|0.9245|0.9293|0.9994|
|1024|57|0.3684|0.4702|0.9151|0.9226|0.9994|
|1034|68|0.4081|0.4675|0.9224|0.9294|0.9982|
|1044|75|0.4257|0.4380|0.9292|0.9131|0.9935|
|1054|60|0.2709|0.4188|0.9119|0.9204|0.9995|
|1064|65|0.4306|0.4983|0.9323|0.9385|0.9995|
|1074|74|0.3633|0.4147|0.9215|0.9250|0.9996|
|1084|62|0.4025|0.3947|0.9203|0.9142|0.9972|
|1094|82|0.4379|0.4748|0.9472|0.9511|0.9973|

### Fixed review budgets

Mean entry precision, with mean recall and lift for policy 1.1. Hours assume 15 minutes per selection.

|K|Hours|Amount|Legacy|Modern|Modern recall|Modern lift|
|---|---|---|---|---|---|---|
|50|12.5000|0.1580|0.4720|0.5540|0.3985|23.9356|
|100|25.0000|0.0870|0.3710|0.3820|0.5467|16.4180|
|250|62.5000|0.0548|0.1852|0.1880|0.6704|8.0523|
|500|125.0000|0.0402|0.1118|0.1142|0.8108|4.8697|
|1000|250.0000|0.0304|0.0692|0.0691|0.9828|2.9512|
|2500|625.0000|0.0230|0.0280|0.0279|0.9925|1.1922|

### Threshold sensitivity

Means across the ten holdouts. FP counts unlabeled selections. Averaging ratios by seed differs from pooling counts.

|Policy|Minimum|Selected|Hits|FP|Precision|Recall|F1|FPR|Hours|
|---|---|---|---|---|---|---|---|---|---|
|legacy|10|680.2000|61.1000|619.1000|0.0899|0.8686|0.1628|0.2111|170.0500|
|legacy|20|150.5000|44.9000|105.6000|0.2981|0.6394|0.4059|0.0360|37.6250|
|legacy|30|97.8000|37.4000|60.4000|0.3828|0.5318|0.4436|0.0206|24.4500|
|legacy|40|54.6000|23.7000|30.9000|0.4374|0.3391|0.3801|0.0105|13.6500|
|legacy|50|16.6000|11.5000|5.1000|0.6960|0.1642|0.2625|0.0017|4.1500|
|legacy|60|3.7000|3.3000|0.4000|0.9042|0.0474|0.0887|0.0001|0.9250|
|legacy|70|2.2000|2.0000|0.2000|0.7524|0.0280|0.0534|0.0001|0.5500|
|modern|10|681.5000|62.2000|619.3000|0.0914|0.8836|0.1654|0.2112|170.3750|
|modern|20|151.9000|46.0000|105.9000|0.3026|0.6561|0.4134|0.0361|37.9750|
|modern|30|98.9000|38.1000|60.8000|0.3855|0.5438|0.4495|0.0207|24.7250|
|modern|40|26.1000|18.2000|7.9000|0.6983|0.2606|0.3777|0.0027|6.5250|
|modern|50|14.5000|12.7000|1.8000|0.8770|0.1822|0.2992|0.0006|3.6250|
|modern|60|4.2000|3.9000|0.3000|0.9399|0.0553|0.1024|0.0001|1.0500|
|modern|70|1.5000|1.5000|0.0000|0.9000|0.0212|0.0410|0.0000|0.3750|

### Scenario coverage at 40

Pooled within each scenario, counting a multi-label entry in each applicable scenario. Entry-level metrics above count it once.

|Scenario|Examples|Legacy recovery|Modern recovery|
|---|---|---|---|
|close|73|0.8356|0.0548|
|duplicate|101|0.3564|0.3564|
|large|82|0.3659|0.4146|
|late|88|0.0227|0.0227|
|near|77|0.0909|0.0779|
|rare|86|0.2093|0.0465|
|repeat reversal|10|0.0000|1.0000|
|self|92|0.9022|0.9348|
|weekend|94|0.0000|0.0000|

### Interpretation

Mean AP improved from 0.3806 to 0.4417, but seed 1084 declined from 0.4025 to 0.3947. Mean precision at 50 rose from 47.2% to 55.4%. At 1,000 and 2,500, modern precision was slightly lower. At 40 points the mean queue fell from 54.6 to 26.1 and reviewer time from 13.65 to 6.53 hours. The tradeoff was fewer recovered entries and slightly lower F1. Close recovery fell from 83.56% to 5.48%. In particular, R008 plus R010 previously yielded 40 points and now shares a 30-point category cap. Weekend recovery was zero for both policies. R012 caught all ten designed repeat releases, a narrow template test. A reviewer should separately assess close and timing risks. Do not adopt a new threshold from these holdouts.

[Full stored results](../backend/evaluation.json.gz) include PR curves, pair overlap, distributions and variability for each budget. [Definitions and assumptions](STATISTICAL_METHODOLOGY.md) explain denominators and data separation.

## Accountability, reporting and verification

[Individual mode](SECURITY.md) supports six roles with Argon2id passwords and one-hour tokens. The first provisioned member disables shared demo access. The investigation history records assignment, rationale, evidence references, conclusion, review and reopening. Reader detail responses redact evidence and notes. API events are append-oriented. Authorized exports include JSON and eleven Excel tabs with frozen filters, numeric cents, source metadata, reconciliation formulas, priority selections and investigation decisions. Imported strings are explicit text. Spreadsheet software recalculates formulas. No binary evidence storage or finalized opinion is supplied.

- 37 backend tests passed using SQLite and again using PostgreSQL 16.16 for the API fixtures. Tests cover omissions, imbalance, duplicates, wrong periods and entities, prior continuity, credit balances, compound lines, absent controls, reversal chains and partial offsets, ranking, permissions, session expiry, review independence, evidence isolation and workbook safety. Alembic reached 111_access. The PostgreSQL fixtures use separate schemas. Browser checks exercised the migrated database.
- Five Vitest cases passed. TypeScript and Vite built successfully. Chromium exercised key access, actual server-backed dashboard data, journal detail, JSON, upload, analysis, review queue, monthly filters, Excel, links, activity and changing synthetic seeds and rankings. Individual roles were tested at API level. The suite reports a TestClient deprecation warning and Vite dependency and bundle warnings.
- [Benchmark details](PERFORMANCE.md) include the 9.089 s retrospective 1.1 run and peak 315,224 KiB RSS. No sustained throughput guarantee follows.
- Run ./install.sh followed by ./dev.sh as described in the [README](../README.md). Vite serves the UI on 5173 and proxies /api to FastAPI on 8000. Both are bound to all interfaces. PostgreSQL remains on loopback. The preview host was accepted locally. An outbound proxy blocked requesting the owner-only hosted URL from the cloud computer. No public deployment was performed.

## Change inventory and boundaries

Backend changes cover schema, migrations, ingestion, assurance, simulation, analytics, reversals, validation and its compressed archive, identity, API, workbook, benchmark, tests and requirements. Frontend changes cover main, Evaluation, styles, Vite host configuration, tests and browser automation. The development scripts, CI, README, screenshots and technical guides are updated. install.sh already installs requirements and the locked frontend dependencies. See [limitations](LIMITATIONS.md) for unmet acceptance criteria, [roadmap](ROADMAP.md) for later recommendations and [audit methodology](AUDIT_METHODOLOGY.md) for guidance access limitations.

[Overview](overview.png) · [Journal review](journal.png) · [Monthly reconciliation](trial.png) · [Evaluation](evaluation.png)

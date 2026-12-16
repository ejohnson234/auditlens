# Simulation protocol

Northstar Supply is fictional. Seed 42 uses 50,000 events in 2025. Weighted event templates produce sales, receipts, purchases, payments, payroll, expense allocations, debt and closing activity. Amounts are skewed, some rounded, with recurring payroll, elevated fourth-quarter activity and both scheduled and manual posts. Vendor invoices can split across two debits. This is a transaction simulator without customer subledger settlement or a validated opening financial position.

The default 2.5% injection chance after entry one yielded 1,318 labels. Duplicate 181, rare pair 173, self-approval 167, close 167, near duplicate 166, late 159, weekend 153, large 152. Exact and near copies derive from the preceding journal. Only the injected copy is labeled. Natural events overlap the scenarios. Generation does not guarantee each injection crosses its corresponding threshold.

Run python simulate.py --n 500 --seed 7 --defect missing from backend to replace the generated demo files for an extraction test. Other defect options include line, account, date, amount, blank, duplicate and imbalance. Controls accumulate from events before the first journal is altered. labels.json and defects.json stay outside the application. Run python seed.py to regenerate the principal files. No genuine case labels are used.

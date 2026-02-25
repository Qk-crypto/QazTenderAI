# QazTender AI — EU-only dataset (TED) with weak labels

This ZIP contains:

- `qaztender_eu_weaklabels_sample.csv` — sample dataset (2,000 rows) with weak labels (train immediately).
- `build_eu_ted_dataset.py` — builder script to generate a large dataset from an EU TED CSV subset.

## Why EU-only now?
If you don't have EDS / Goszakup API access, EU TED gives you large real procurement text at scale.
Later you can add Kazakhstan sources without changing your model architecture.

## Source references
- EU TED dataset listing: https://data.europa.eu/data/datasets/ted-1?locale=en
- TED API docs (optional): https://docs.ted.europa.eu/api/latest/index.html

## Build the full dataset
1) Download a TED CSV subset file from the EU dataset page (save as `data/ted.csv`).
2) Run:

```bash
pip install pandas
python build_eu_ted_dataset.py --ted_csv data/ted.csv --out data/qaztender_eu.csv --limit 300000
```

## Output columns
- tender_id, country, source, title, spec_text
- buyer, supplier, num_bidders, currency, published_date
- weak labels:
  - label_spec_manipulation
  - label_low_competition
  - weak_overall_risk

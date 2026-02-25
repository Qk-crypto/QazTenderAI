import json
import requests

PDF_PATH = r"C:\Users\админ\Downloads\Lot_4320820_2026-02-25.pdf"

print("---- EXTRACT ----")

with open(PDF_PATH, "rb") as f:
    r = requests.post(
        "http://127.0.0.1:8000/extract/file?currency=EUR",
        files={"file": f},
    )

print("Status:", r.status_code)
draft = r.json()

print("Title:", (draft.get("title") or "")[:120])
print("Spec length:", len(draft.get("spec_text") or ""))
print("Items count:", len(draft.get("items") or []))

open("draft.json", "w", encoding="utf-8").write(
    json.dumps(draft, ensure_ascii=False, indent=2)
)

print("\n---- ANALYZE ----")

r2 = requests.post(
    "http://127.0.0.1:8000/analyze?debug=true",
    json=draft,
)

print("Status:", r2.status_code)
analysis = r2.json()

p = analysis.get("price_intelligence", {})

print("Query:", p.get("query_item_name"))
print("Data source:", p.get("data_source"), "Confidence:", p.get("confidence"))
print("Market mean:", p.get("market_mean"))
print("Deviation %:", p.get("deviation_pct"))
print("First 5 samples:", (p.get("market_distribution_samples") or [])[:5])

open("analysis.json", "w", encoding="utf-8").write(
    json.dumps(analysis, ensure_ascii=False, indent=2)
)
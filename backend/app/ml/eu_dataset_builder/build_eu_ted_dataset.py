# QazTender AI — EU-only Dataset Builder (TED) with Weak Labels
# Run this on your machine (TED CSV should be downloaded locally for reliability).
#
# Source references:
# - EU TED dataset listing: https://data.europa.eu/data/datasets/ted-1?locale=en
# - TED API docs (optional): https://docs.ted.europa.eu/api/latest/index.html
#
# Usage:
#   pip install pandas
#   python build_eu_ted_dataset.py --ted_csv data/ted.csv --out data/qaztender_eu.csv --limit 300000
#
import argparse, csv, re
from pathlib import Path

def canonicalize(text: str) -> str:
    if not text:
        return ""
    t = text.replace("\u00a0", " ")
    t = re.sub(r"[\t\r]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"(\d),(\d)", r"\1.\2", t)
    return t

def weak_labels(spec_text: str, num_bidders):
    text = (spec_text or "").lower()
    brand_flag = 1 if any(b in text for b in ["dell","hp","lenovo","asus","apple","samsung","canon","epson","cisco"]) else 0
    no_equiv_flag = 1 if ("equivalent not allowed" in text or "no equivalent" in text) else 0
    ultra_specific = 1 if len(re.findall(r"\b\d+(?:\.\d+)?\b", text)) >= 10 else 0
    rare_cert = 1 if any(k in text for k in ["iso 27001","fips 140","common criteria","eal4","certificate","certification"]) else 0
    spec_manip = 1 if (brand_flag or no_equiv_flag or ultra_specific or rare_cert) else 0
    comp_flag = 1 if (str(num_bidders).strip() != "" and int(float(num_bidders)) <= 1) else 0
    overall = 0.65*spec_manip + 0.35*comp_flag
    overall_risk = int(round(overall*100))
    return {
        "label_spec_manipulation": spec_manip,
        "label_low_competition": comp_flag,
        "weak_overall_risk": overall_risk
    }

def detect_columns(df):
    def find(pred):
        for c in df.columns:
            if pred(c.lower()):
                return c
        return None
    title_col = find(lambda c: c in ["title","notice_title","document_title","title_en"] or c == "title" or "title" == c)
    desc_col = find(lambda c: "description" in c)
    country_col = find(lambda c: "country" in c)
    buyer_col = find(lambda c: "buyer" in c or "contracting" in c)
    supplier_col = find(lambda c: "supplier" in c or "winner" in c)
    bidders_col = find(lambda c: "bidders" in c or "tenders_received" in c)
    currency_col = find(lambda c: "currency" in c)
    id_col = find(lambda c: c in ["notice_id","id","id_notice_can","id_notice"] or ("notice" in c and "id" in c))
    date_col = find(lambda c: "date" in c and ("publish" in c or "publication" in c))
    return dict(title_col=title_col, desc_col=desc_col, country_col=country_col, buyer_col=buyer_col,
                supplier_col=supplier_col, bidders_col=bidders_col, currency_col=currency_col, id_col=id_col, date_col=date_col)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ted_csv", required=True, help="Path to a local TED CSV subset file")
    ap.add_argument("--out", required=True, help="Output CSV path")
    ap.add_argument("--limit", type=int, default=300000, help="Max rows to read")
    args = ap.parse_args()

    import pandas as pd
    df = pd.read_csv(args.ted_csv, nrows=args.limit, low_memory=False)
    c = detect_columns(df)

    rows = []
    for _, r in df.iterrows():
        title = str(r.get(c["title_col"], "")) if c["title_col"] else ""
        desc  = str(r.get(c["desc_col"], "")) if c["desc_col"] else ""
        spec = canonicalize((title + " " + desc).strip())
        if not spec:
            continue
        num_bidders = r.get(c["bidders_col"], "") if c["bidders_col"] else ""
        row = {
            "tender_id": str(r.get(c["id_col"], "")) if c["id_col"] else "",
            "country": str(r.get(c["country_col"], "EU")) if c["country_col"] else "EU",
            "source": "EU_TED",
            "title": title[:400],
            "spec_text": spec[:20000],
            "buyer": str(r.get(c["buyer_col"], ""))[:400] if c["buyer_col"] else "",
            "supplier": str(r.get(c["supplier_col"], ""))[:400] if c["supplier_col"] else "",
            "num_bidders": num_bidders,
            "currency": str(r.get(c["currency_col"], "EUR")) if c["currency_col"] else "EUR",
            "published_date": str(r.get(c["date_col"], ""))[:50] if c["date_col"] else ""
        }
        row.update(weak_labels(spec, num_bidders))
        rows.append(row)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else []
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for rr in rows:
            w.writerow(rr)

    print(f"Wrote {len(rows)} rows to {out_path}")

if __name__ == "__main__":
    main()

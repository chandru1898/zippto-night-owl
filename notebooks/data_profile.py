from pathlib import Path
import pandas as pd

files = sorted(Path("data").glob("*.csv"))
if not files:
    raise SystemExit("No CSV files found. Run this from the zippto-night-owl folder.")

out = []
for f in files:
    print("Reading", f.name)
    df = pd.read_csv(f, dtype=str)
    out.append(f"\n## {f.name}: {len(df)} rows, {df.duplicated().sum()} exact duplicates")
    for c in df.columns:
        s = df[c].dropna()
        out.append(f"\n{c}: nulls={df[c].isna().sum()}, unique={s.nunique()}")
        out.append(f"  sample: {s.head(3).tolist()}")
        if s.nunique() <= 50:
            out.append(f"  values: {s.value_counts().to_dict()}")
        if any(k in c.lower() for k in ("time", "date", "_at", "_ts")):
            fmt = s.str.replace(r"[0-9]", "9", regex=True).value_counts()
            out.append(f"  formats: {fmt.head(8).to_dict()}")
        neg = (pd.to_numeric(s, errors="coerce") < 0).sum()
        if neg:
            out.append(f"  negatives: {neg}")

Path("report").mkdir(exist_ok=True)
Path("report/data_profile.txt").write_text("\n".join(out), encoding="utf-8")
print("Done")
"""
Create a DuckDB database from the processed CSVs, run every query in
sql/03_business_questions.sql and save each result to reports/sql_results/.

Run from the project root:
    python src/run_sql.py
"""
import os
import re
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)  # the load script uses paths relative to the project root

DB = ROOT / "olist.duckdb"
RESULTS = ROOT / "reports" / "sql_results"
RESULTS.mkdir(parents=True, exist_ok=True)


def main() -> None:
    if DB.exists():
        DB.unlink()
    con = duckdb.connect(str(DB))
    con.execute((ROOT / "sql" / "01_create_tables.sql").read_text())
    print(con.execute((ROOT / "sql" / "02_load_data_duckdb.sql").read_text()).df().to_string(index=False))

    text = (ROOT / "sql" / "03_business_questions.sql").read_text()
    blocks = re.split(r"^-- @name:\s*", text, flags=re.M)[1:]
    for block in blocks:
        name, sql = block.split("\n", 1)
        name = name.strip()
        df = con.execute(sql).df()
        df.to_csv(RESULTS / f"{name}.csv", index=False)
        print(f"\n=== {name} ({len(df)} rows) ===")
        print(df.head(12).to_string(index=False))
    con.close()


if __name__ == "__main__":
    main()

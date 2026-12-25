"""Repeatable CSV import: checksum, preserve raw file, validate, load in one transaction."""
import argparse
import csv
import hashlib
import io
import json
import os
import shutil
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

PIPELINE_VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parent.parent


def read_csv(data: bytes):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    headers = reader.fieldnames or []
    if not headers or len(set(headers)) != len(headers):
        raise ValueError(f"CSV needs a header row with unique names, got {headers}")
    return headers, list(reader)


def parse_count(text):
    cleaned = (text or "").strip().replace(",", "")
    if not (cleaned.isascii() and cleaned.isdigit()):
        raise ValueError(f"not a non-negative whole number: {text!r}")
    return int(cleaned)


def validate(rows, mapping, year):
    """Yield (row_number, raw_row, record_or_None, reason_or_None)."""
    seen = set()
    for number, row in enumerate(rows, start=2):  # line 1 is the header
        try:
            if None in row:
                raise ValueError("more fields than headers")
            station = " ".join((row[mapping["station"]] or "").split())
            if not station:
                raise ValueError("missing station name")
            if station.casefold().split()[-1] == "total":
                raise ValueError("summary row, not a station")
            total = parse_count(row[mapping["total"]])
            fatal = parse_count(row[mapping["fatal"]])
            if fatal > total:
                raise ValueError("fatal crashes exceed total crashes")
            if station.casefold() in seen:
                raise ValueError("duplicate station")
            seen.add(station.casefold())
            yield number, row, (station, year, total, fatal), None
        except ValueError as error:
            yield number, row, None, str(error)


def import_file(conn, source_id, path, mapping, year, raw_dir=ROOT / "data/raw"):
    sources = {s["source_id"]: s for s in json.loads((ROOT / "data/catalogue.json").read_text())}
    if source_id not in sources:
        raise ValueError(f"unknown source {source_id}; choose from {sorted(sources)}")
    path = Path(path)
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    headers, rows = read_csv(data)
    missing = [column for column in mapping.values() if column not in headers]
    if missing:
        raise ValueError(f"columns {missing} not in file; headers are {headers}")

    raw_path = Path(raw_dir) / source_id / f"{digest}.csv"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    if not raw_path.exists():
        shutil.copyfile(path, raw_path)

    results = list(validate(rows, mapping, year))
    valid = sum(1 for r in results if r[2])
    if valid == 0:
        reasons = sorted({r[3] for r in results if r[3]})[:5]
        raise ValueError(f"no valid rows, nothing imported; check the column names. Reasons: {reasons}")
    source = sources[source_id]
    fields = ("source_id", "name", "publisher", "url", "licence", "period", "coverage", "file_type")

    with conn.transaction(), conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO dataset_sources ({','.join(fields)}) VALUES ({','.join(['%s'] * len(fields))}) "
            "ON CONFLICT (source_id) DO NOTHING",
            [source[f] for f in fields],
        )
        cur.execute(
            "INSERT INTO dataset_imports (source_id, file_name, file_sha256, raw_path, pipeline_version,"
            " column_mapping, valid_rows, rejected_rows) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) "
            "ON CONFLICT (source_id, file_sha256, pipeline_version) DO NOTHING RETURNING id",
            (source_id, path.name, digest, str(raw_path), PIPELINE_VERSION,
             Jsonb({**mapping, "year": year}), valid, len(results) - valid),
        )
        inserted = cur.fetchone()
        if inserted is None:
            return {"status": "duplicate_file", "sha256": digest}
        import_id = inserted[0]
        for number, row, record, reason in results:
            payload = {str(key): value for key, value in row.items()}
            cur.execute("INSERT INTO raw_records VALUES (%s,%s,%s,%s)",
                        (import_id, number, Jsonb(payload), reason))
            if record:
                cur.execute("INSERT INTO station_crash_aggregates VALUES (%s,%s,%s,%s,%s,%s)",
                            (import_id, number, *record))

    return {
        "status": "imported",
        "import_id": str(import_id),
        "sha256": digest,
        "valid_rows": valid,
        "rejected": [{"line": n, "reason": why} for n, _, _, why in results if why],
    }


def main():
    parser = argparse.ArgumentParser(description="Import a station-wise crash CSV")
    parser.add_argument("file")
    parser.add_argument("--source", required=True)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--station-column", required=True)
    parser.add_argument("--total-column", required=True)
    parser.add_argument("--fatal-column", required=True)
    args = parser.parse_args()
    mapping = {"station": args.station_column, "total": args.total_column, "fatal": args.fatal_column}
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        print(json.dumps(import_file(conn, args.source, args.file, mapping, args.year), indent=2))


if __name__ == "__main__":
    main()

"""All data here is SYNTHETIC test input, not Bengaluru statistics."""
import os
from pathlib import Path

import psycopg
import pytest

from ingestion.importer import import_file

MAPPING = {"station": "Station", "total": "Total", "fatal": "Fatal"}
CSV = """Station,Total,Fatal
Synthetic A,10,2
Synthetic B,"1,200",5
Synthetic A,3,1
,4,0
Synthetic C,2,9
Synthetic D,n/a,0
Total,100,10
Synthetic East Total,100,10
Synthetic E,1,0,extra
"""


@pytest.fixture
def conn():
    with psycopg.connect(os.environ["TEST_DATABASE_URL"], autocommit=True) as connection:
        connection.execute("DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public")
        connection.execute((Path(__file__).parent.parent / "db/migration/V1__ingestion.sql").read_text())
        yield connection


def run(conn, tmp_path, text=CSV, mapping=MAPPING):
    file = tmp_path / "synthetic.csv"
    file.write_text(text)
    return import_file(conn, "btp-station-crashes-2024", file, mapping, 2024, tmp_path / "raw")


def count(conn, table):
    return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def test_valid_and_rejected_rows(conn, tmp_path):
    result = run(conn, tmp_path)
    assert result["valid_rows"] == 2
    assert [r["line"] for r in result["rejected"]] == [4, 5, 6, 7, 8, 9, 10]
    assert count(conn, "raw_records") == 9
    assert count(conn, "station_crash_aggregates") == 2
    assert len(list((tmp_path / "raw").rglob("*.csv"))) == 1


def test_same_file_is_not_imported_twice(conn, tmp_path):
    run(conn, tmp_path)
    assert run(conn, tmp_path)["status"] == "duplicate_file"
    assert count(conn, "dataset_imports") == 1


def test_swapped_columns_can_be_retried(conn, tmp_path):
    text = "Station,Total,Fatal\nSynthetic A,10,2\n"
    with pytest.raises(ValueError, match="no valid rows"):
        run(conn, tmp_path, text, {**MAPPING, "total": "Fatal", "fatal": "Total"})
    assert run(conn, tmp_path, text)["status"] == "imported"


def test_wrong_column_names_load_nothing(conn, tmp_path):
    with pytest.raises(ValueError, match="not in file"):
        run(conn, tmp_path, mapping={**MAPPING, "fatal": "Killed"})
    assert count(conn, "dataset_imports") == 0

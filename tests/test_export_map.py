"""SYNTHETIC data only."""
from ingestion.boundaries import load
from ingestion.export_map import build, normalise
from ingestion.importer import import_file
from tests.test_boundaries import kml, square
from tests.test_importer import MAPPING, conn  # noqa: F401 (fixture)
from pathlib import Path


def test_normalise():
    assert normalise("Synthetic-A Traffic Police Station") == normalise("synthetic a")
    assert normalise("Synthetic A Traffic PS") == "synthetic a"
    assert normalise("Synthetic East") != normalise("Synthetic West")


def test_matches_and_reports_the_rest(conn, tmp_path):
    conn.execute((Path(__file__).parent.parent / "db/migration/V3__jurisdictions.sql").read_text())
    csv = tmp_path / "s.csv"
    csv.write_text("Station,Total,Fatal\nSynthetic A,10,2\nSynthetic Z,4,0\n")
    imported = import_file(conn, "btp-station-crashes-2024", csv, MAPPING, 2024, tmp_path / "raw")
    boundary = kml(tmp_path, square("Synthetic A Traffic PS"),
                   square("Synthetic B", "2,2 2,3 3,3 3,2 2,2"))
    load(conn, boundary, tmp_path / "raw")
    digest = conn.execute("SELECT file_sha256 FROM boundary_imports").fetchone()[0]

    result = build(conn, imported["import_id"], digest)
    totals = [f["properties"]["total_crashes"] for f in result["geojson"]["features"]]
    assert totals == [10, None]
    assert result["unmatched_stations"] == ["Synthetic Z"]
    assert result["unmatched_jurisdictions"] == ["Synthetic B"]

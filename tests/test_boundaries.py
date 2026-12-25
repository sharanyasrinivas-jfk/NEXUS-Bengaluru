"""SYNTHETIC shapes only."""
import os
from pathlib import Path

import psycopg
import pytest

from ingestion.boundaries import load


def square(name, coords="0,0,0 0,1,0 1,1,0 1,0,0 0,0,0"):
    return (f"<Placemark><name>{name}</name><Polygon><outerBoundaryIs><LinearRing>"
            f"<coordinates>{coords}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>")


def kml(tmp_path, *marks):
    file = tmp_path / "synthetic.kml"
    file.write_text('<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
                    + "".join(marks) + "</Document></kml>")
    return file


@pytest.fixture
def conn():
    with psycopg.connect(os.environ["TEST_DATABASE_URL"], autocommit=True) as connection:
        connection.execute("DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public")
        connection.execute("CREATE EXTENSION postgis")
        connection.execute((Path(__file__).parent.parent / "db/migration/V3__jurisdictions.sql").read_text())
        yield connection


def test_loads_once_and_answers_point_queries(conn, tmp_path):
    file = kml(tmp_path, square("Synthetic A"))
    assert load(conn, file, tmp_path / "raw") == 1
    assert load(conn, file, tmp_path / "raw") == 0
    found = conn.execute("SELECT name FROM jurisdictions WHERE "
                         "ST_Contains(boundary, ST_SetSRID(ST_Point(0.5, 0.5), 4326))").fetchall()
    assert found == [("Synthetic A",)]


def test_self_intersecting_polygon_aborts_everything(conn, tmp_path):
    bowtie = "0,0 1,1 1,0 0,1 0,0"
    file = kml(tmp_path, square("Synthetic A"), square("Synthetic B", bowtie))
    with pytest.raises(psycopg.errors.CheckViolation):
        load(conn, file, tmp_path / "raw")
    assert conn.execute("SELECT count(*) FROM boundary_imports").fetchone()[0] == 0

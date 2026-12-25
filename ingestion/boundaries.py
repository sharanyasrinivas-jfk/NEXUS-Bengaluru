"""Load jurisdiction polygons from KML. All or nothing: a bad placemark aborts the import."""
import argparse
import hashlib
import os
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
SOURCE_URL = ("https://data.opencity.in/dataset/bengaluru-traffic-police-jurisdictions/"
              "resource/bengaluru-traffic-police-jurisdictions-map-2022")
NS = "{http://www.opengis.net/kml/2.2}"


def placemarks(data: bytes, name_field=None):
    """Yield (name, geometry_xml). The name is <name>, or the SimpleData field given. Blank names yield ''."""
    for mark in ET.fromstring(data).iter(f"{NS}Placemark"):
        if name_field:
            values = [d.text for d in mark.iter(f"{NS}SimpleData") if d.get("name") == name_field]
            if not values:
                raise ValueError(f"placemark has no field {name_field!r}")
            name = " ".join((values[0] or "").split())
        else:
            name = (mark.findtext(f"{NS}name") or "").strip()
        geometry = mark.find(f"{NS}MultiGeometry")
        if geometry is None:
            geometry = mark.find(f"{NS}Polygon")
        if geometry is None:
            raise ValueError(f"placemark without a polygon: {name!r}")
        yield name, ET.tostring(geometry, encoding="unicode")


def load(conn, path, raw_dir=ROOT / "data/raw", name_field=None):
    path = Path(path)
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    found = list(placemarks(data, name_field))
    marks = [mark for mark in found if mark[0]]
    if len(found) > len(marks):
        print(f"skipped {len(found) - len(marks)} placemark(s) with a blank name")
    if not marks:
        raise ValueError("no placemarks found")
    raw = Path(raw_dir) / "jurisdictions" / f"{digest}.kml"
    raw.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, raw)
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("INSERT INTO boundary_imports (file_sha256, source_url) VALUES (%s,%s) "
                    "ON CONFLICT DO NOTHING RETURNING 1", (digest, SOURCE_URL))
        if cur.fetchone() is None:
            return 0
        for name, xml in marks:
            # Invalid polygons are rejected by the table constraint rather than silently repaired.
            cur.execute("INSERT INTO jurisdictions (file_sha256, name, boundary) VALUES "
                        "(%s,%s, ST_Multi(ST_Force2D(ST_GeomFromKML(%s))))", (digest, name, xml))
    return len(marks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import jurisdiction boundaries from KML")
    parser.add_argument("file")
    parser.add_argument("--name-field", help="SimpleData field holding the name, e.g. Traffic_PS")
    args = parser.parse_args()
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        print(f"imported {load(connection, args.file, name_field=args.name_field)} jurisdictions")

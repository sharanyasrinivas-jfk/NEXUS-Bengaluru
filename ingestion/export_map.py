"""Export jurisdiction polygons with crash counts as GeoJSON.

Names must match exactly after normalising case, punctuation, spacing and a trailing
"traffic police station" style suffix. There is no fuzzy matching: unmatched names are reported.
"""
import argparse
import json
import os
import re

import psycopg

SUFFIX = re.compile(r"( traffic)?( police station| ps)?$")


def normalise(name):
    words = " ".join(re.sub(r"[^\w]+", " ", name.casefold()).split())
    return SUFFIX.sub("", words)


def keyed(rows, label):
    result = {}
    for row in rows:
        key = normalise(row[0])
        if key in result:
            raise ValueError(f"two {label} names both normalise to {key!r}")
        result[key] = row
    return result


def build(conn, import_id, boundary_sha256, aliases=None):
    aliases = {normalise(k): normalise(v) for k, v in (aliases or {}).items()}
    crashes = keyed(conn.execute(
        "SELECT station_name, year, total_crashes, fatal_crashes FROM station_crash_aggregates "
        "WHERE import_id = %s", (import_id,)).fetchall(), "station")
    renamed = {aliases.get(key, key): row for key, row in crashes.items()}
    if len(renamed) != len(crashes):
        raise ValueError("aliases map two stations onto one name")
    crashes = renamed
    areas = keyed(conn.execute(
        "SELECT name, ST_AsGeoJSON(boundary) FROM jurisdictions WHERE file_sha256 = %s",
        (boundary_sha256,)).fetchall(), "jurisdiction")
    if not crashes or not areas:
        raise ValueError("no rows for that import_id or boundary checksum")

    features = []
    for key, (name, geometry) in sorted(areas.items()):
        row = crashes.get(key)
        features.append({
            "type": "Feature",
            "geometry": json.loads(geometry),
            # null, not zero, when no figure was matched
            "properties": {"name": name,
                           "year": row[1] if row else None,
                           "total_crashes": row[2] if row else None,
                           "fatal_crashes": row[3] if row else None},
        })
    return {
        "geojson": {"type": "FeatureCollection", "features": features},
        "unmatched_stations": sorted(crashes[k][0] for k in crashes.keys() - areas.keys()),
        "unmatched_jurisdictions": sorted(areas[k][0] for k in areas.keys() - crashes.keys()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-id", required=True)
    parser.add_argument("--boundaries", required=True, help="SHA-256 of the imported KML")
    parser.add_argument("--out", required=True)
    parser.add_argument("--aliases", help="JSON file of station name -> jurisdiction name")
    args = parser.parse_args()
    aliases = {}
    if args.aliases:
        with open(args.aliases) as handle:
            aliases = {k: v for k, v in json.load(handle).items() if not k.startswith("_")}
    with psycopg.connect(os.environ["DATABASE_URL"]) as connection:
        result = build(connection, args.import_id, args.boundaries, aliases)
    with open(args.out, "w") as handle:
        json.dump(result.pop("geojson"), handle)
    print(json.dumps(result, indent=2))

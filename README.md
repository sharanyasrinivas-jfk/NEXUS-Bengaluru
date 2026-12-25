# Bengaluru Road Safety Intelligence

Status: **early work, Milestone 1 partly implemented.** A Spring Boot backend is written but **not yet compiled or run**. A basic static map page exists. No AI model or full frontend yet.

## Implemented
- Source catalogue, station-wise CSV import and KML boundary import into PostGIS
- GeoJSON export and a static SVG map page
- Run on real 2024 counts and 2022 boundaries (files in `data/source/`, public domain per OpenCity)

## Results on the real files
- 50 station rows imported; 15 subtotal rows rejected; station sums match the file's totals (4800 crashes, 852 fatal)
- 46 jurisdictions loaded; 1 blank placemark skipped
- 42 matched, covering 3957 of 4800 crashes and 690 of 852 fatal
- Unmatched names are listed by the export command; they are not guessed

Caveats: the boundaries are from 2022 and the counts from 2024, so a drawn area may not be the
area its station covered in 2024. Name matches in `data/station_aliases.json` are hand-made and
should be verified. Counts are not adjusted for area, population or traffic.

```bash
python -m ingestion.importer data/source/station_crashes_2024.csv --source btp-station-crashes-2024 \
  --year 2024 --station-column Station --total-column "2024-Total crashes" --fatal-column "2024-Fatal crashes"
python -m ingestion.boundaries data/source/traffic_jurisdictions_2022.kml --name-field Traffic_PS
python -m ingestion.export_map --import-id <id> --boundaries <kml sha256> \
  --aliases data/station_aliases.json --out map.geojson
```

## Written, not yet compiled or tested
- Login with 15-minute JWT, BCrypt passwords, role checks
- Dataset list, detail, quality and import-history APIs (uses JdbcClient, not JPA)
- Refresh tokens, rate limiting, audit logging and import over API are not written

## Not yet done
- The 2007-2024 yearly file is not imported
- Road network, analytics APIs, AI, planning, offline app and integrity features

## Continuous integration
`.github/workflows/ci.yml` runs the Python and Java tests on every push. It has not run yet.

## View the map
Open `viewer/index.html` in a browser and choose the exported `map.geojson`.
It is a plain SVG page (no base map), not yet checked in a real browser. Tests: `node --test viewer/map.test.js`

## Data flow
```mermaid
flowchart LR
    CSV[Station CSV] --> I[importer] --> DB[(PostGIS)]
    KML[Jurisdiction KML] --> B[boundaries] --> DB
    DB --> E[export_map] --> G[map.geojson] --> V[viewer]
    DB --> API[Spring Boot APIs - not yet compiled]
```

## Data limits
The 2024 station-wise file is described as total and fatal crashes per police
station. The resource page lists no coordinates or timestamps, so it cannot support
accident points, DBSCAN on events, or hourly analysis.

## Run
```bash
echo "POSTGRES_PASSWORD=choose-one" > .env
docker compose up -d db          # not yet tested with Docker
export POSTGRES_PASSWORD=choose-one
export JWT_SECRET=$(openssl rand -hex 32)
export ADMIN_PASSWORD=choose-another
(cd backend && mvn spring-boot:run)   # creates the tables; run before importing
# in a second terminal:
pip install -r requirements.txt
export DATABASE_URL=postgresql://roadsafety:choose-one@localhost:5432/roadsafety
# then the import commands shown under "Results on the real files"
```

## Test
Tests **drop the public schema**, so set `TEST_DATABASE_URL` to a throwaway database.

```bash
TEST_DATABASE_URL=postgresql://user:password@localhost:5432/scratch python -m pytest
```
Test data is synthetic.

Backend tests need a fresh, empty database:

```bash
cd backend
POSTGRES_PASSWORD=choose-one JDBC_URL=jdbc:postgresql://localhost:5432/your_test_db mvn test
```

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE dataset_sources (
    source_id  text PRIMARY KEY,
    name       text NOT NULL,
    publisher  text NOT NULL,
    url        text NOT NULL,
    licence    text NOT NULL,
    period     text NOT NULL,
    coverage   text NOT NULL,
    file_type  text NOT NULL
);

CREATE TABLE dataset_imports (
    id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id        text NOT NULL REFERENCES dataset_sources,
    file_name        text NOT NULL,
    file_sha256      char(64) NOT NULL,
    raw_path         text NOT NULL,
    pipeline_version text NOT NULL,
    column_mapping   jsonb NOT NULL,
    imported_at      timestamptz NOT NULL DEFAULT now(),
    valid_rows       integer NOT NULL,
    rejected_rows    integer NOT NULL,
    UNIQUE (source_id, file_sha256, pipeline_version)
);

CREATE TABLE raw_records (
    import_id  uuid NOT NULL REFERENCES dataset_imports,
    row_number integer NOT NULL,
    payload    jsonb NOT NULL,
    reject_reason text,
    PRIMARY KEY (import_id, row_number)
);

-- Aggregates only: these sources carry no event location or time.
CREATE TABLE station_crash_aggregates (
    import_id     uuid NOT NULL REFERENCES dataset_imports,
    row_number    integer NOT NULL,
    station_name  text NOT NULL,
    year          smallint NOT NULL,
    total_crashes integer NOT NULL CHECK (total_crashes >= 0),
    fatal_crashes integer NOT NULL CHECK (fatal_crashes BETWEEN 0 AND total_crashes),
    PRIMARY KEY (import_id, row_number),
    UNIQUE (import_id, station_name, year),
    FOREIGN KEY (import_id, row_number) REFERENCES raw_records
);

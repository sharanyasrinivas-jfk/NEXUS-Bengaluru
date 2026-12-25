CREATE TABLE boundary_imports (
    file_sha256 char(64) PRIMARY KEY,
    source_url  text NOT NULL,
    imported_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE jurisdictions (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    file_sha256 char(64) NOT NULL REFERENCES boundary_imports,
    name        text NOT NULL,
    boundary    geometry(MultiPolygon, 4326) NOT NULL CHECK (ST_IsValid(boundary)),
    UNIQUE (file_sha256, name)
);
CREATE INDEX jurisdictions_boundary_gix ON jurisdictions USING gist (boundary);

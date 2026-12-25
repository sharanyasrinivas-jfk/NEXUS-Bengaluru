package com.blrroadsafety.datasets;

import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Repository;

@Repository
class DatasetRepository {
    static final String LIST = "SELECT * FROM dataset_sources ORDER BY source_id LIMIT ? OFFSET ?";
    static final String ONE = "SELECT * FROM dataset_sources WHERE source_id = ?";
    static final String HISTORY = """
            SELECT id, source_id, file_name, file_sha256, pipeline_version, imported_at, valid_rows, rejected_rows
            FROM dataset_imports ORDER BY imported_at DESC, id LIMIT ? OFFSET ?""";
    static final String QUALITY = """
            SELECT i.id AS import_id, i.imported_at, r.reject_reason, count(*) AS row_count
            FROM dataset_imports i JOIN raw_records r ON r.import_id = i.id
            WHERE i.source_id = ?
            GROUP BY i.id, i.imported_at, r.reject_reason
            ORDER BY i.imported_at DESC, i.id, r.reject_reason NULLS FIRST""";

    private final JdbcClient db;

    DatasetRepository(JdbcClient db) {
        this.db = db;
    }

    List<Map<String, Object>> list(int size, long offset) {
        return db.sql(LIST).params(size, offset).query().listOfRows();
    }

    Optional<Map<String, Object>> find(String sourceId) {
        return db.sql(ONE).param(sourceId).query().listOfRows().stream().findFirst();
    }

    List<Map<String, Object>> history(int size, long offset) {
        return db.sql(HISTORY).params(size, offset).query().listOfRows();
    }

    List<Map<String, Object>> quality(String sourceId) {
        return db.sql(QUALITY).param(sourceId).query().listOfRows();
    }
}

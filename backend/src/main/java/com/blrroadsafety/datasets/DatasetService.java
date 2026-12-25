package com.blrroadsafety.datasets;

import java.util.List;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
class DatasetService {
    private final DatasetRepository repository;

    DatasetService(DatasetRepository repository) {
        this.repository = repository;
    }

    List<Map<String, Object>> list(int page, int size) {
        return repository.list(size, (long) page * size);
    }

    Map<String, Object> get(String sourceId) {
        return repository.find(sourceId)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Unknown dataset"));
    }

    List<Map<String, Object>> quality(String sourceId) {
        get(sourceId);
        return repository.quality(sourceId);
    }

    List<Map<String, Object>> history(int page, int size) {
        return repository.history(size, (long) page * size);
    }
}

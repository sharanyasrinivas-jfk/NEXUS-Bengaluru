package com.blrroadsafety.datasets;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import java.util.List;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/datasets")
class DatasetController {
    private final DatasetService datasets;

    DatasetController(DatasetService datasets) {
        this.datasets = datasets;
    }

    @GetMapping
    List<Map<String, Object>> list(@RequestParam(defaultValue = "0") @Min(0) int page,
            @RequestParam(defaultValue = "20") @Min(1) @Max(100) int size) {
        return datasets.list(page, size);
    }

    @GetMapping("/import-history")
    List<Map<String, Object>> history(@RequestParam(defaultValue = "0") @Min(0) int page,
            @RequestParam(defaultValue = "20") @Min(1) @Max(100) int size) {
        return datasets.history(page, size);
    }

    @GetMapping("/{id}")
    Map<String, Object> get(@PathVariable String id) {
        return datasets.get(id);
    }

    @GetMapping("/{id}/quality")
    List<Map<String, Object>> quality(@PathVariable String id) {
        return datasets.quality(id);
    }
}

from check_solver_path import classify, load_problems, DEFAULT_PROBLEMS


def test_solver_path_check_partitions_all_89_problems() -> None:
    buckets = classify(load_problems(DEFAULT_PROBLEMS))
    mapped = buckets["routed_mapped"]
    assert len(mapped) + len(buckets["unmapped"]) == 89
    assert len(buckets["match"]) + len(buckets["differ"]) == len(mapped)
    assert {item["id"] for item in buckets["match"]} | {item["id"] for item in buckets["differ"]} == {
        item["id"] for item in mapped
    }

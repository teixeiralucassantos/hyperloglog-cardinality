import random

import pytest

from hyperloglog_cardinality import HyperLogLog


class TestHyperLogLog:
    def test_an_empty_estimator_estimates_zero(self):
        assert HyperLogLog(precision=10).estimate_cardinality() == 0.0

    def test_adding_the_same_item_repeatedly_estimates_close_to_one(self):
        hll = HyperLogLog(precision=12)
        for _ in range(1000):
            hll.add("only-item")
        assert abs(hll.estimate_cardinality() - 1) < 1

    def test_estimate_is_reasonably_close_to_a_known_distinct_count(self):
        hll = HyperLogLog(precision=12)
        for i in range(5000):
            hll.add(f"item-{i}")
        estimate = hll.estimate_cardinality()
        assert abs(estimate - 5000) / 5000 < 0.1

    def test_duplicate_items_do_not_inflate_the_estimate(self):
        hll = HyperLogLog(precision=12)
        for i in range(1000):
            for _ in range(5):
                hll.add(f"item-{i}")
        estimate = hll.estimate_cardinality()
        assert abs(estimate - 1000) / 1000 < 0.15

    def test_rejects_a_precision_outside_the_supported_range(self):
        with pytest.raises(ValueError):
            HyperLogLog(precision=2)
        with pytest.raises(ValueError):
            HyperLogLog(precision=20)


class TestRandomStressAgainstKnownDistinctCounts:
    def test_many_random_known_cardinalities_stay_within_error_tolerance(self):
        """The core correctness property: the estimated
        cardinality must stay within a generous error tolerance of
        the true, known number of distinct items, across many
        random trials of varying size and with duplicated
        streams (which must not inflate the estimate)."""
        rng = random.Random(1)
        for _ in range(20):
            true_count = rng.choice([100, 500, 1000, 5000, 20000])
            hll = HyperLogLog(precision=12)
            items = [f"item-{i}" for i in range(true_count)]
            stream = items * 3
            rng.shuffle(stream)
            for item in stream:
                hll.add(item)

            estimate = hll.estimate_cardinality()
            relative_error = abs(estimate - true_count) / true_count
            assert relative_error <= 0.15

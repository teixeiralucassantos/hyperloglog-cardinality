# hyperloglog-cardinality

HyperLogLog - a probabilistic structure for estimating the number
of distinct items ("cardinality") in a large multiset using very
little memory - built entirely from scratch.

## Decisions worth knowing

- **Each item's hash selects a register by its leading `precision`
  bits, and the longest run of leading zeros in the *remaining*
  bits is recorded in that register** (only if it exceeds what is
  already stored there) - seeing a long run of leading zeros is
  individually rare for any one hash, so observing a long run
  somewhere among many registers is a signal that many distinct
  items have been hashed.
- **The harmonic mean of `2^-register` across all registers
  (scaled by the bias-correction constant `alpha`) is the raw
  cardinality estimate** - using the harmonic mean rather than the
  arithmetic mean is what keeps a single outlier register (an
  unusually long run seen by chance) from dominating the estimate.
- **A small-range correction kicks in when the raw estimate is
  small relative to the register count**: with few distinct items,
  many registers remain at zero, and the raw harmonic-mean formula
  becomes inaccurate in that regime, so a separate "linear
  counting" formula (`num_registers * ln(num_registers /
  zero_registers)`) is used instead when triggered.
- **Duplicate items never inflate the estimate**: re-adding an
  already-seen item produces the same hash and therefore the same
  leading-zero run, which can only ever match or be less than what
  that register already stores, so it is simply a no-op in
  practice.

## Usage

```python
from hyperloglog_cardinality import HyperLogLog

hll = HyperLogLog(precision=14)
for visitor_id in visitor_stream:
    hll.add(visitor_id)

hll.estimate_cardinality()   # approximately the number of distinct visitor_ids
```

## Tests

`pytest` (6 tests) plus an end-to-end demo: a unique-website-
visitor-counting scenario, a repeated-single-item case, an empty-
estimator case, and 20 random trials across varying known
cardinalities (100 to 20,000 distinct items, each duplicated) with
the estimate checked against the true count within a generous
error tolerance.

- `test_many_random_known_cardinalities_stay_within_error_tolerance`
  is the strongest available correctness check - confirming the
  estimate stays close to the true, known distinct count across
  many random trial sizes, including verifying that duplicated
  items in the stream do not inflate it.

## Known limitations

- No support for merging two independently built `HyperLogLog`
  estimators into one (a real strength of the algorithm in
  distributed settings, taking the element-wise maximum of their
  registers) - this project does not expose that operation.
- Accuracy depends on `precision`; the standard error is
  approximately `1.04 / sqrt(2 ** precision)`, so a low precision
  trades memory for a looser estimate.

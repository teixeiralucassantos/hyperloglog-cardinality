"""HyperLogLog - a probabilistic structure for estimating the
number of distinct items ("cardinality") in a large multiset using
very little memory - built from scratch.

Each item is hashed into a bit string; its first `b` bits select
one of `2^b` registers, and the position of the leftmost 1-bit in
the *remaining* bits is recorded in that register if it exceeds
what is already stored there. Seeing a long run of leading zeros
in a hash is individually rare, so the longest run observed across
many independent items is a (biased, hence the correction
constant) signal of roughly how many distinct items have been
hashed - more distinct items means more chances to see a longer
run somewhere among the registers.
"""

from __future__ import annotations

import hashlib
import math

__all__ = ["HyperLogLog"]

_HASH_BITS = 64


def _alpha(num_registers: int) -> float:
    """The standard bias-correction constant, which converges to
    this closed form as the register count grows; this project
    uses it directly since every register count it supports is
    already large enough for the asymptotic value to be accurate."""
    return 0.7213 / (1 + 1.079 / num_registers)


class HyperLogLog:
    """A HyperLogLog cardinality estimator using `2 ** precision`
    registers, each tracking the longest leading-zero run seen in
    that register's share of hashed items.

    Higher `precision` means more registers, which means a more
    accurate estimate at the cost of more memory - standard error
    is approximately `1.04 / sqrt(2 ** precision)`.
    """

    def __init__(self, precision: int = 14) -> None:
        if not (4 <= precision <= 16):
            raise ValueError("precision must be between 4 and 16")
        self._precision = precision
        self._num_registers = 1 << precision
        self._registers = [0] * self._num_registers

    def _hash(self, item: str) -> int:
        digest = hashlib.sha256(item.encode("utf-8")).digest()
        return int.from_bytes(digest[:8], "big")

    def add(self, item: str) -> None:
        hash_value = self._hash(item)
        register_index = hash_value >> (_HASH_BITS - self._precision)

        remaining_bits = hash_value & ((1 << (_HASH_BITS - self._precision)) - 1)
        remaining_width = _HASH_BITS - self._precision

        leading_zero_run = 1
        bit_position = remaining_width - 1
        while bit_position >= 0 and not (remaining_bits >> bit_position) & 1:
            leading_zero_run += 1
            bit_position -= 1

        if leading_zero_run > self._registers[register_index]:
            self._registers[register_index] = leading_zero_run

    def estimate_cardinality(self) -> float:
        """Returns the estimated number of distinct items added so
        far."""
        num_registers = self._num_registers
        raw_estimate = _alpha(num_registers) * num_registers**2 / sum(
            2.0**-register for register in self._registers
        )

        zero_registers = self._registers.count(0)
        if raw_estimate <= 2.5 * num_registers and zero_registers > 0:
            return num_registers * math.log(num_registers / zero_registers)

        return raw_estimate

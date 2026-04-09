from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Protocol


@dataclass
class TestResult:
    test_name: str
    observed_stat: int
    simulated_stats: List[int]
    pmf: Dict[int, float]
    cdf: Dict[int, float]
    p_right: float
    p_two_tailed: float
    alpha: float
    verdict: str


class StatTest(Protocol):
    name: str

    def run(
        self,
        sequence: str,
        simulation_count: int,
        alpha: float,
        random_seed: int | None = None,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> TestResult:
        ...

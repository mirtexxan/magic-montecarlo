from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass
from typing import Callable, List

from tests import StatTest, TestResult


@dataclass
class MonteCarloEngine:
    tests: List[StatTest]

    def run_all(
        self,
        sequence: str,
        simulation_count: int,
        alpha: float,
        random_seed: int | None = None,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> List[TestResult]:
        results = []
        for test in self.tests:
            result = test.run(
                sequence=sequence,
                simulation_count=simulation_count,
                alpha=alpha,
                random_seed=random_seed,
                progress_callback=progress_callback,
            )
            results.append(result)
        return results


class TripletNonOverlappingTest:
    name = "Triplette non sovrapposte (2M + 1T)"

    @staticmethod
    def _count_triplets(sequence: str, block_size: int = 3) -> int:
        blocks = len(sequence) // block_size
        count = 0
        for i in range(blocks):
            chunk = sequence[i * block_size : (i + 1) * block_size]
            lands = chunk.count("T")
            if lands == 1:
                count += 1
        return count

    @staticmethod
    def _random_sequence(deck_size: int, land_count: int, rng: random.Random) -> str:
        land_positions = set(rng.sample(range(deck_size), land_count))
        cards = ["T" if i in land_positions else "M" for i in range(deck_size)]
        return "".join(cards)

    @staticmethod
    def _build_result(
        observed: int,
        simulated: List[int],
        simulation_count: int,
        alpha: float,
        name: str,
    ) -> TestResult:
        counter = Counter(simulated)
        pmf = {k: v / simulation_count for k, v in sorted(counter.items())}

        cdf = {}
        cumulative = 0.0
        for k in sorted(pmf.keys()):
            cumulative += pmf[k]
            cdf[k] = cumulative

        right_extreme = sum(1 for x in simulated if x >= observed)
        left_extreme = sum(1 for x in simulated if x <= observed)

        # Add-one smoothing keeps p-values non-zero for finite simulation sets.
        p_right = (right_extreme + 1) / (simulation_count + 1)
        p_left = (left_extreme + 1) / (simulation_count + 1)
        p_two = min(1.0, 2.0 * min(p_left, p_right))

        verdict = (
            "Possibile segnale di ordinamento artificiale"
            if p_right < alpha
            else "Compatibile con mescolamento casuale"
        )

        return TestResult(
            test_name=name,
            observed_stat=observed,
            simulated_stats=simulated,
            pmf=pmf,
            cdf=cdf,
            p_right=p_right,
            p_two_tailed=p_two,
            alpha=alpha,
            verdict=verdict,
        )

    def run(
        self,
        sequence: str,
        simulation_count: int,
        alpha: float,
        random_seed: int | None = None,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> TestResult:
        deck_size = len(sequence)
        land_count = sequence.count("T")
        rng = random.Random(random_seed)
        observed = self._count_triplets(sequence)

        simulated = []
        update_interval = max(1, simulation_count // 100)
        for i in range(simulation_count):
            seq = self._random_sequence(deck_size, land_count, rng)
            simulated.append(self._count_triplets(seq))
            done = i + 1
            if progress_callback and (done % update_interval == 0 or done == simulation_count):
                progress_callback(done, simulation_count)

        return self._build_result(
            observed=observed,
            simulated=simulated,
            simulation_count=simulation_count,
            alpha=alpha,
            name=self.name,
        )


class TripletOverlappingTest(TripletNonOverlappingTest):
    name = "Triplette sovrapposte (2M + 1T)"

    @staticmethod
    def _count_triplets(sequence: str, block_size: int = 3) -> int:
        if len(sequence) < block_size:
            return 0

        count = 0
        for i in range(len(sequence) - block_size + 1):
            chunk = sequence[i : i + block_size]
            lands = chunk.count("T")
            if lands == 1:
                count += 1
        return count


class TripletNonOverlappingToroidalTest(TripletNonOverlappingTest):
    name = "Triplette non sovrapposte toroidali (media 3 fasi, 2M + 1T)"

    @staticmethod
    def _count_triplets(sequence: str, block_size: int = 3) -> float:
        n = len(sequence)
        if n < block_size:
            return 0.0

        blocks_per_phase = n // block_size
        if blocks_per_phase == 0:
            return 0.0

        phase_counts = []
        for phase in range(block_size):
            count = 0
            for b in range(blocks_per_phase):
                start = (phase + b * block_size) % n
                chunk = "".join(sequence[(start + j) % n] for j in range(block_size))
                if chunk.count("T") == 1:
                    count += 1
            phase_counts.append(count)

        return sum(phase_counts) / block_size

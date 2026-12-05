"""The ten calculation properties of spec §7 Phase 8, at engine level (plan §6.2;
NFR-TST-001; AC-26.2). Each is one Hypothesis property.

Engine level means the engine's part of each guarantee: it receives E(o) from the
`resolution` module (I-7), so properties about which evidence is eligible, imported or
finalized are completed by I-5, I-7 and I-8.
"""

from __future__ import annotations

import copy
from fractions import Fraction as F

import pytest
from hypothesis import given
from hypothesis import strategies as st

from argos.engine import (
    Configuration,
    ConflictingEvidence,
    Dataset,
    Status,
    normalize,
    outcome_result,
    pool,
)
from tests.engine.strategies import dataset, evidence

configurations = st.builds(
    Configuration.of,
    mean_target=st.integers(0, 20).map(lambda k: F(k, 4)),
    observation_threshold=st.integers(0, 20).map(lambda k: F(k, 4)),
    percentage_target=st.integers(0, 100),
    diagnostic_difference_threshold=st.integers(0, 20).map(lambda k: F(k, 4)),
    low_n_threshold=st.integers(1, 100),
    instrument_share_threshold=st.integers(0, 100),
    course_share_threshold=st.integers(0, 100),
)


# 1. The pooled distribution's mean equals official attainment exactly, at every level.
@given(evidence())
def test_1_pooled_mean_equals_attainment_exactly(ds: list[Dataset]) -> None:
    result = outcome_result(ds)
    if result.n == 0:
        assert result.attainment is None and result.statistics is None
        return
    assert result.statistics is not None
    assert result.statistics.mean == result.attainment == result.pool.distribution.mean
    # The same holds for every dataset on its own (component level).
    for d in ds:
        single = outcome_result([d])
        assert single.statistics is None or single.statistics.mean == single.attainment


# 2. ΣT/ΣN equals the direct calculation over every individual observation.
@given(evidence(min_datasets=1))
def test_2_sum_t_over_sum_n_equals_direct_calculation(ds: list[Dataset]) -> None:
    observations = [
        normalize(raw, d.scale).value
        for d in ds
        for raw, count in d.frequencies
        for _ in range(count)
    ]
    result = pool(ds)
    assert result.n == len(observations) == sum(d.n for d in ds)
    assert result.total == sum(observations, F(0)) == sum((d.total for d in ds), F(0))
    if observations:
        assert result.attainment == sum(observations, F(0)) / len(observations)


# 3. An extra mapping path to evidence already in E(o) changes nothing.
@given(evidence(min_datasets=1), st.data())
def test_3_an_extra_mapping_path_changes_nothing(ds: list[Dataset], data: st.DataObject) -> None:
    again = data.draw(st.lists(st.sampled_from(ds), min_size=1))
    assert outcome_result(ds + again) == outcome_result(ds)
    # As a PLO: the same datasets reached through two CLOs, with overlap.
    split = data.draw(st.integers(0, len(ds)))
    clo_a, clo_b = ds[: split + 1], ds[split:]
    plo = outcome_result(clo_a + clo_b, mapped_clos={"A": clo_a, "B": clo_b})
    assert (plo.n, plo.attainment) == (pool(ds).n, pool(ds).attainment)


# 4. Re-supplying an unchanged dataset adds nothing; one key cannot name two contents.
@given(evidence(min_datasets=1), st.data())
def test_4_an_unchanged_reimport_adds_nothing(ds: list[Dataset], data: st.DataObject) -> None:
    original = data.draw(st.sampled_from(ds))
    copy_ = Dataset.of(
        original.key,
        original.scale.maximum,
        dict(original.frequencies),
        minimum=original.scale.minimum,
        source=original.source,
    )
    assert copy_ == original and copy_ is not original
    assert outcome_result([*ds, copy_]) == outcome_result(ds)
    changed = Dataset.of(original.key, original.scale.maximum, {F(0): original.n + 1})
    with pytest.raises(ConflictingEvidence):
        pool([*ds, changed])


# 5. Datasets with identical scores but different provenance are both counted.
@given(evidence(min_datasets=1), st.data())
def test_5_identical_scores_stay_distinguishable(ds: list[Dataset], data: st.DataObject) -> None:
    twin_of = data.draw(st.sampled_from(ds))
    twin = Dataset.of(
        "twin", twin_of.scale.maximum, dict(twin_of.frequencies), minimum=twin_of.scale.minimum
    )
    before, after = pool(ds), pool([*ds, twin])
    assert after.n == before.n + twin_of.n
    assert after.total == before.total + twin_of.total
    assert len(after.datasets) == len(before.datasets) + 1


# 6. Reordering datasets or their frequency rows changes nothing.
@given(evidence(), st.randoms(use_true_random=False))
def test_6_reordering_changes_nothing(ds: list[Dataset], rnd: object) -> None:
    import random

    assert isinstance(rnd, random.Random)
    shuffled = []
    for d in ds:
        rows = list(d.frequencies)
        rnd.shuffle(rows)
        shuffled.append(
            Dataset.of(d.key, d.scale.maximum, rows, minimum=d.scale.minimum, source=d.source)
        )
    rnd.shuffle(shuffled)
    assert outcome_result(shuffled) == outcome_result(ds)


# 7. A score of zero is a valid observation.
@given(evidence(), st.integers(1, 40))
def test_7_zero_is_valid(ds: list[Dataset], zeros: int) -> None:
    zero = Dataset.of("zeros", 10, {0: zeros})
    before, after = pool(ds), pool([*ds, zero])
    assert after.n == before.n + zeros
    assert after.total == before.total
    assert after.attainment is not None
    assert outcome_result([zero]).status is Status.CALCULATED
    assert outcome_result([zero]).attainment == 0


# 8. No evidence is not zero.
@given(evidence(), st.integers(1, 3))
def test_8_no_evidence_is_not_zero(ds: list[Dataset], empties: int) -> None:
    blanks = [Dataset.of(f"empty{i}", 10, {}) for i in range(empties)]
    assert pool([*ds, *blanks]).attainment == pool(ds).attainment
    assert outcome_result(blanks).attainment is None
    assert outcome_result(blanks).status is Status.INSUFFICIENT_EVIDENCE
    assert outcome_result([]).status is Status.NOT_ASSESSED
    # An unassessed CLO is excluded from the diagnostic, never counted as 0.
    if pool(ds).n:
        plo = outcome_result(ds, mapped_clos={"assessed": ds, "unassessed": blanks})
        assert plo.diagnostic is not None
        assert plo.diagnostic.value == pool(ds).attainment
        assert plo.status is Status.INCOMPLETE_COVERAGE


# 9. Changes after a result is taken alter nothing in it; it reproduces from what it recorded.
@given(evidence(), evidence(), configurations, configurations)
def test_9_later_changes_alter_nothing(
    ds: list[Dataset], later: list[Dataset], config: Configuration, changed: Configuration
) -> None:
    result = outcome_result(ds, config)
    frozen = copy.deepcopy(result)
    recorded = result.record()
    renamed = [Dataset.of(f"later-{d.key}", d.scale.maximum, dict(d.frequencies)) for d in later]
    outcome_result([*ds, *renamed], changed)  # more evidence, different settings
    assert result == frozen
    assert result.record() == recorded
    assert outcome_result(result.pool.datasets, result.configuration) == result
    # Settings never change official attainment.
    assert outcome_result(ds, changed).attainment == result.attainment


# 10. Evidence shared across outcomes and programs is used by each, never duplicated.
@given(evidence(min_datasets=2), st.data())
def test_10_shared_evidence_is_not_duplicated(ds: list[Dataset], data: st.DataObject) -> None:
    pick = st.lists(st.sampled_from(ds), min_size=1)
    program_a = {"CLO 1": data.draw(pick), "CLO 2": data.draw(pick)}
    program_b = {"CLO 1": data.draw(pick), "CLO 3": data.draw(pick)}

    def plo(mapping: dict[str, list[Dataset]]) -> tuple[int, F | None]:
        members = [d for path in mapping.values() for d in path]
        result = outcome_result(members, mapped_clos=mapping)
        distinct = {d.key: d for d in members}.values()
        assert result.n == sum(d.n for d in distinct)
        return result.n, result.attainment

    a_alone = plo(program_a)
    plo(program_b)
    assert plo(program_a) == a_alone
    # An accreditation outcome over both PLOs counts each dataset once.
    everything = [d for m in (program_a, program_b) for p in m.values() for d in p]
    assert pool(everything).n == sum(d.n for d in {d.key: d for d in everything}.values())


@given(dataset("d", min_size=1))
def test_capped_and_floored_observations_are_counted(d: Dataset) -> None:
    capped = sum(c for raw, c in d.frequencies if normalize(raw, d.scale).capped)
    floored = sum(c for raw, c in d.frequencies if normalize(raw, d.scale).floored)
    assert (d.capped_count, d.floored_count) == (capped, floored)
    assert d.n == sum(c for _, c in d.frequencies)
    assert all(0 <= value <= 5 for value, _ in d.distribution.items)

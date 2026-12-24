from typing import Any

import pytest

from src.api.configurator.compatibility import CompatibilityChecker, IssueSeverity, Part


def part(component_id: int, category: str, quantity: int = 1, **specs: Any) -> Part:
    return Part(component_id=component_id, name=f"{category}-{component_id}", category=category, specs=specs, quantity=quantity)


@pytest.fixture
def checker() -> CompatibilityChecker:
    return CompatibilityChecker()


@pytest.fixture
def valid_build() -> list[Part]:
    return [
        part(1, "cpu", socket="AM5", tdp=105),
        part(2, "motherboard", socket="AM5", memory_type="DDR5", memory_slots=4, form_factor="ATX"),
        part(3, "ram", memory_type="DDR5", modules=2),
        part(4, "gpu", tdp=220, length_mm=300),
        part(5, "storage"),
        part(6, "psu", wattage=750),
        part(7, "case", supported_form_factors=["ATX", "mATX"], max_gpu_length_mm=360),
        part(8, "cooler", sockets=["AM5", "AM4"], max_tdp=150),
    ]


def codes(report) -> set[str]:  # type: ignore[no-untyped-def]
    return {issue.code for issue in report.issues}


def replace(parts: list[Part], new: Part) -> list[Part]:
    return [new if p.component_id == new.component_id else p for p in parts]


def test_valid_build(checker: CompatibilityChecker, valid_build: list[Part]) -> None:
    report = checker.check(valid_build)
    assert report.issues == []
    assert report.is_compatible and report.is_complete


def test_missing_required_categories(checker: CompatibilityChecker) -> None:
    report = checker.check([part(1, "cpu", socket="AM5")])
    assert not report.is_complete
    assert set(report.missing_categories) == {"motherboard", "ram", "storage", "psu", "case"}


def test_socket_mismatch(checker: CompatibilityChecker, valid_build: list[Part]) -> None:
    report = checker.check(replace(valid_build, part(1, "cpu", socket="LGA1700", tdp=105)))
    assert "socket_mismatch" in codes(report)
    assert not report.is_compatible


def test_memory_type_mismatch(checker: CompatibilityChecker, valid_build: list[Part]) -> None:
    report = checker.check(replace(valid_build, part(3, "ram", memory_type="DDR4")))
    assert "memory_type_mismatch" in codes(report)


def test_not_enough_memory_slots(checker: CompatibilityChecker, valid_build: list[Part]) -> None:
    report = checker.check(replace(valid_build, part(3, "ram", quantity=3, memory_type="DDR5", modules=2)))
    assert "not_enough_memory_slots" in codes(report)


def test_case_form_factor(checker: CompatibilityChecker, valid_build: list[Part]) -> None:
    report = checker.check(replace(valid_build, part(7, "case", supported_form_factors=["mITX"])))
    assert "form_factor_mismatch" in codes(report)


def test_gpu_too_long(checker: CompatibilityChecker, valid_build: list[Part]) -> None:
    report = checker.check(replace(valid_build, part(4, "gpu", tdp=220, length_mm=400)))
    assert "gpu_too_long" in codes(report)


def test_psu_too_weak_is_error(checker: CompatibilityChecker, valid_build: list[Part]) -> None:
    report = checker.check(replace(valid_build, part(6, "psu", wattage=400)))
    assert "psu_too_weak" in codes(report)
    assert not report.is_compatible


def test_psu_low_headroom_is_only_warning(checker: CompatibilityChecker, valid_build: list[Part]) -> None:
    # Потребление: 100 + 105 + 220 = 425 Вт, рекомендовано 510.
    report = checker.check(replace(valid_build, part(6, "psu", wattage=450)))
    assert [i.severity for i in report.issues] == [IssueSeverity.WARNING]
    assert report.is_compatible


def test_two_cpus_not_allowed(checker: CompatibilityChecker, valid_build: list[Part]) -> None:
    report = checker.check([*valid_build, part(9, "cpu", socket="AM5")])
    assert "too_many_parts" in codes(report)


def test_rules_skip_missing_specs(checker: CompatibilityChecker) -> None:
    parts = [part(i, c) for i, c in enumerate(["cpu", "motherboard", "ram", "storage", "psu", "case"], start=1)]
    report = checker.check(parts)
    assert report.issues == []
    assert report.is_complete

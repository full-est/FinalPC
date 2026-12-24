"""Проверка совместимости комплектующих. Чистая доменная логика: никакой БД и HTTP.

Каждое правило — функция `(PartsByCategory) -> Iterable[CompatibilityIssue]`.
Если нужной характеристики в specs нет, правило молча пропускается.

Ключи specs, которые используются правилами:
    cpu:         socket (str), tdp (int, Вт)
    motherboard: socket (str), memory_type (str), memory_slots (int), form_factor (str)
    ram:         memory_type (str), modules (int, планок в комплекте; по умолчанию 1)
    gpu:         tdp (int, Вт), length_mm (int)
    psu:         wattage (int, Вт)
    case:        supported_form_factors (list[str]), max_gpu_length_mm (int)
    cooler:      sockets (list[str]), max_tdp (int, Вт)
"""

from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class CategorySlug(StrEnum):
    CPU = "cpu"
    MOTHERBOARD = "motherboard"
    RAM = "ram"
    GPU = "gpu"
    STORAGE = "storage"
    PSU = "psu"
    CASE = "case"
    COOLER = "cooler"


REQUIRED_CATEGORIES: frozenset[str] = frozenset(
    {CategorySlug.CPU, CategorySlug.MOTHERBOARD, CategorySlug.RAM, CategorySlug.STORAGE, CategorySlug.PSU, CategorySlug.CASE}
)
SINGLE_INSTANCE_CATEGORIES: frozenset[str] = frozenset(
    {CategorySlug.CPU, CategorySlug.MOTHERBOARD, CategorySlug.PSU, CategorySlug.CASE, CategorySlug.COOLER}
)

BASE_SYSTEM_POWER_W = 100  # материнская плата, накопители, вентиляторы
PSU_RECOMMENDED_HEADROOM = 1.2


class IssueSeverity(StrEnum):
    ERROR = "error"  # сборка неработоспособна
    WARNING = "warning"  # работать будет, но есть риски


@dataclass(frozen=True, slots=True)
class Part:
    component_id: int
    name: str
    category: str
    specs: dict[str, Any]
    quantity: int = 1


@dataclass(frozen=True, slots=True)
class CompatibilityIssue:
    code: str
    message: str
    severity: IssueSeverity
    component_ids: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class CompatibilityReport:
    issues: list[CompatibilityIssue] = field(default_factory=list)
    missing_categories: list[str] = field(default_factory=list)

    @property
    def is_compatible(self) -> bool:
        return all(issue.severity is not IssueSeverity.ERROR for issue in self.issues)

    @property
    def is_complete(self) -> bool:
        return not self.missing_categories


PartsByCategory = dict[str, list[Part]]
Rule = Callable[[PartsByCategory], Iterable[CompatibilityIssue]]


def _single(parts: PartsByCategory, category: str) -> Part | None:
    items = parts.get(category, [])
    return items[0] if len(items) == 1 and items[0].quantity == 1 else None


def _error(code: str, message: str, *parts: Part) -> CompatibilityIssue:
    return CompatibilityIssue(code, message, IssueSeverity.ERROR, tuple(p.component_id for p in parts))


def _warning(code: str, message: str, *parts: Part) -> CompatibilityIssue:
    return CompatibilityIssue(code, message, IssueSeverity.WARNING, tuple(p.component_id for p in parts))


# --- Правила ---------------------------------------------------------------


def rule_cpu_socket(parts: PartsByCategory) -> Iterable[CompatibilityIssue]:
    cpu, board = _single(parts, CategorySlug.CPU), _single(parts, CategorySlug.MOTHERBOARD)
    if cpu and board and cpu.specs.get("socket") and board.specs.get("socket"):
        if cpu.specs["socket"] != board.specs["socket"]:
            yield _error(
                "socket_mismatch",
                f"Сокет процессора ({cpu.specs['socket']}) не совпадает с сокетом платы ({board.specs['socket']})",
                cpu,
                board,
            )


def rule_memory_type(parts: PartsByCategory) -> Iterable[CompatibilityIssue]:
    board = _single(parts, CategorySlug.MOTHERBOARD)
    if not board or not board.specs.get("memory_type"):
        return
    for ram in parts.get(CategorySlug.RAM, []):
        if ram.specs.get("memory_type") and ram.specs["memory_type"] != board.specs["memory_type"]:
            yield _error(
                "memory_type_mismatch",
                f"Плата поддерживает {board.specs['memory_type']}, а память — {ram.specs['memory_type']}",
                ram,
                board,
            )


def rule_memory_slots(parts: PartsByCategory) -> Iterable[CompatibilityIssue]:
    board = _single(parts, CategorySlug.MOTHERBOARD)
    rams = parts.get(CategorySlug.RAM, [])
    slots = board.specs.get("memory_slots", board.specs.get("ram_slots")) if board else None
    if not rams or not slots:
        return
    modules = sum(int(r.specs.get("modules", 1)) * r.quantity for r in rams)
    if modules > int(slots):
        yield _error(
            "not_enough_memory_slots",
            f"Планок памяти: {modules}, слотов на плате: {slots}",
            board,
            *rams,
        )


def rule_case_form_factor(parts: PartsByCategory) -> Iterable[CompatibilityIssue]:
    board, case = _single(parts, CategorySlug.MOTHERBOARD), _single(parts, CategorySlug.CASE)
    if not board or not case:
        return
    supported = case.specs.get("supported_form_factors", case.specs.get("form_factors"))
    form_factor = board.specs.get("form_factor")
    if supported and form_factor and form_factor not in supported:
        yield _error("form_factor_mismatch", f"Корпус не поддерживает платы формата {form_factor}", board, case)


def rule_gpu_length(parts: PartsByCategory) -> Iterable[CompatibilityIssue]:
    case = _single(parts, CategorySlug.CASE)
    if not case or not case.specs.get("max_gpu_length_mm"):
        return
    for gpu in parts.get(CategorySlug.GPU, []):
        if gpu.specs.get("length_mm") and int(gpu.specs["length_mm"]) > int(case.specs["max_gpu_length_mm"]):
            yield _error("gpu_too_long", "Видеокарта не помещается в корпус", gpu, case)


def power_draw(parts: Iterable[Part]) -> int:
    consumers = (p for p in parts if p.category in (CategorySlug.CPU, CategorySlug.GPU))
    return BASE_SYSTEM_POWER_W + sum(int(p.specs.get("tdp", 0)) * p.quantity for p in consumers)


def rule_psu_power(parts: PartsByCategory) -> Iterable[CompatibilityIssue]:
    psu = _single(parts, CategorySlug.PSU)
    if not psu or not psu.specs.get("wattage"):
        return
    consumers = parts.get(CategorySlug.CPU, []) + parts.get(CategorySlug.GPU, [])
    required = power_draw(consumers)
    wattage = int(psu.specs["wattage"])
    if wattage < required:
        yield _error("psu_too_weak", f"Мощности БП ({wattage} Вт) не хватает: нужно минимум {required} Вт", psu)
    elif wattage < required * PSU_RECOMMENDED_HEADROOM:
        recommended = int(required * PSU_RECOMMENDED_HEADROOM)
        yield _warning("psu_low_headroom", f"Рекомендуется БП от {recommended} Вт для запаса мощности", psu)


def rule_cooler(parts: PartsByCategory) -> Iterable[CompatibilityIssue]:
    cpu, cooler = _single(parts, CategorySlug.CPU), _single(parts, CategorySlug.COOLER)
    if not cpu or not cooler:
        return
    sockets, socket = cooler.specs.get("sockets"), cpu.specs.get("socket")
    if sockets and socket and socket not in sockets:
        yield _error("cooler_socket_mismatch", f"Кулер не поддерживает сокет {socket}", cpu, cooler)
    capacity = cooler.specs.get("max_tdp", cooler.specs.get("tdp"))
    if capacity and cpu.specs.get("tdp") and int(cpu.specs["tdp"]) > int(capacity):
        yield _warning("cooler_too_weak", "Кулер может не справиться с тепловыделением процессора", cpu, cooler)


DEFAULT_RULES: tuple[Rule, ...] = (
    rule_cpu_socket,
    rule_memory_type,
    rule_memory_slots,
    rule_case_form_factor,
    rule_gpu_length,
    rule_psu_power,
    rule_cooler,
)


class CompatibilityChecker:
    def __init__(self, rules: Sequence[Rule] = DEFAULT_RULES) -> None:
        self._rules = rules

    def check(
        self, parts: Iterable[Part], *, required: frozenset[str] = REQUIRED_CATEGORIES,
        limits: dict[str, int] | None = None,
    ) -> CompatibilityReport:
        by_category: PartsByCategory = defaultdict(list)
        for part in parts:
            by_category[part.category].append(part)

        issues = [issue for rule in self._rules for issue in rule(by_category)]
        if limits is None:
            limits = dict.fromkeys(SINGLE_INSTANCE_CATEGORIES, 1)
        for slug, items in by_category.items():
            limit = limits.get(slug)
            if limit is not None and sum(item.quantity for item in items) > limit:
                issues.append(_error("too_many_parts", f"Максимум для категории «{slug}»: {limit}", *items))
        missing = sorted(required - by_category.keys())
        return CompatibilityReport(issues=issues, missing_categories=missing)

"""Strict, immutable power-network data records for the G3 diagnostic."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any, Mapping, Sequence


SCHEMA_VERSION = 1
PGLIB_RELEASE = "v23.07"
PGLIB_COMMIT = "dc6be4b2f85ca0e776952ec22cbd4c22396ea5a3"
CC_BY_4_0 = "https://creativecommons.org/licenses/by/4.0/"
TRANSFORMATION_NOTICE = (
    "MATPOWER v2 numeric matrices converted to typed JSON; areas and gencost "
    "omitted; stable IDs and source rows added; DC-relevant values unchanged"
)
API_TRANSFORMATION_NOTICE = (
    "MATPOWER v2 numeric matrices converted to typed JSON; gencost omitted; "
    "stable IDs and source rows added; DC-relevant values unchanged"
)
RETAINED_AC_ONLY_FIELDS = (
    "bus.Qd",
    "bus.Bs",
    "bus.Vm",
    "bus.Va",
    "bus.Vmax",
    "bus.Vmin",
    "gen.Pg",
    "gen.Qg",
    "gen.Qmax",
    "gen.Qmin",
    "gen.Vg",
    "gen.mBase",
    "branch.r",
    "branch.b",
    "branch.rateB",
    "branch.rateC",
)


@dataclass(frozen=True)
class PinnedSource:
    case_id: str
    source_file: str
    source_url: str
    source_size_bytes: int
    source_sha256: str
    function_name: str
    stable_id_prefix: str
    expected_source_counts: tuple[int, int, int]
    omitted_sections: tuple[str, ...]
    transformation: str
    header_markers: tuple[str, ...]


PINNED_SOURCES: Mapping[str, PinnedSource] = MappingProxyType({
    "5d4fc2d4a1a282f700c51747e592f5a5ac15fa6d5eadb7df7ae937bbe3063374": PinnedSource(
        case_id="pglib_opf_case24_ieee_rts_v23_07",
        source_file="pglib_opf_case24_ieee_rts.m",
        source_url=(
            "https://raw.githubusercontent.com/power-grid-lib/pglib-opf/"
            f"{PGLIB_COMMIT}/pglib_opf_case24_ieee_rts.m"
        ),
        source_size_bytes=16_409,
        source_sha256="5d4fc2d4a1a282f700c51747e592f5a5ac15fa6d5eadb7df7ae937bbe3063374",
        function_name="pglib_opf_case24_ieee_rts",
        stable_id_prefix="rts24",
        expected_source_counts=(24, 33, 38),
        omitted_sections=("areas", "gencost"),
        transformation=TRANSFORMATION_NOTICE,
        header_markers=(
            "IEEE PES Power Grid Library - Optimal Power Flow - v23.07",
            "https://github.com/power-grid-lib/pglib-opf",
            "Benchmark Group - Typical Operations",
        ),
    ),
    "4ff9ccae95cb7eb03c5cee3900c6eea651e168cfa1dc30cdee46e3fc1f254d57": PinnedSource(
        case_id="pglib_opf_case24_ieee_rts_api_v23_07",
        source_file="pglib_opf_case24_ieee_rts__api.m",
        source_url=(
            "https://raw.githubusercontent.com/power-grid-lib/pglib-opf/"
            f"{PGLIB_COMMIT}/api/pglib_opf_case24_ieee_rts__api.m"
        ),
        source_size_bytes=27_214,
        source_sha256="4ff9ccae95cb7eb03c5cee3900c6eea651e168cfa1dc30cdee46e3fc1f254d57",
        function_name="pglib_opf_case24_ieee_rts__api",
        stable_id_prefix="rts24",
        expected_source_counts=(24, 33, 38),
        omitted_sections=("areas", "gencost"),
        transformation=TRANSFORMATION_NOTICE,
        header_markers=(
            "IEEE PES Power Grid Library - Optimal Power Flow - v23.07",
            "https://github.com/power-grid-lib/pglib-opf",
            "Benchmark Group - Active Power Increase",
        ),
    ),
    "8a2c3bc2f086181a67d786b93397477189563d3c5615fc47c7df063f5a64a7ef": PinnedSource(
        case_id="pglib_opf_case118_ieee_api_v23_07",
        source_file="pglib_opf_case118_ieee__api.m",
        source_url=(
            "https://raw.githubusercontent.com/power-grid-lib/pglib-opf/"
            f"{PGLIB_COMMIT}/api/pglib_opf_case118_ieee__api.m"
        ),
        source_size_bytes=57_242,
        source_sha256="8a2c3bc2f086181a67d786b93397477189563d3c5615fc47c7df063f5a64a7ef",
        function_name="pglib_opf_case118_ieee__api",
        stable_id_prefix="ieee118",
        expected_source_counts=(118, 54, 186),
        omitted_sections=("gencost",),
        transformation=API_TRANSFORMATION_NOTICE,
        header_markers=(
            "IEEE PES Power Grid Library - Optimal Power Flow - v23.07",
            "https://github.com/power-grid-lib/pglib-opf",
            "Benchmark Group - Active Power Increase",
        ),
    ),
    "0ca50da27f0580860a25638ae59c90d1f2cfd33a30351adfe2f98f37e5315373": PinnedSource(
        case_id="pglib_opf_case39_epri_api_v23_07",
        source_file="pglib_opf_case39_epri__api.m",
        source_url=(
            "https://raw.githubusercontent.com/power-grid-lib/pglib-opf/"
            f"{PGLIB_COMMIT}/api/pglib_opf_case39_epri__api.m"
        ),
        source_size_bytes=16_351,
        source_sha256="0ca50da27f0580860a25638ae59c90d1f2cfd33a30351adfe2f98f37e5315373",
        function_name="pglib_opf_case39_epri__api",
        stable_id_prefix="ieee39",
        expected_source_counts=(39, 10, 46),
        omitted_sections=("gencost",),
        transformation=API_TRANSFORMATION_NOTICE,
        header_markers=(
            "IEEE PES Power Grid Library - Optimal Power Flow - v23.07",
            "https://github.com/power-grid-lib/pglib-opf",
            "Benchmark Group - Active Power Increase",
        ),
    ),
})

PINNED_DERIVED_FIXTURES: Mapping[str, tuple[str, int, str]] = MappingProxyType({
    "5d4fc2d4a1a282f700c51747e592f5a5ac15fa6d5eadb7df7ae937bbe3063374": (
        "pglib_opf_case24_ieee_rts_v23_07.json",
        53_863,
        "dab4bc55817bdaf67079518ca3fec6e9ca6c11f72e55a4f4426f8f0f44afbf7f",
    ),
    "4ff9ccae95cb7eb03c5cee3900c6eea651e168cfa1dc30cdee46e3fc1f254d57": (
        "pglib_opf_case24_ieee_rts_api_v23_07.json",
        54_055,
        "e91392631a15ca88307c5477c39e888eeacd489705cd9a8fb7d0c9bcc162353a",
    ),
    "8a2c3bc2f086181a67d786b93397477189563d3c5615fc47c7df063f5a64a7ef": (
        "pglib_opf_case118_ieee_api_v23_07.json",
        208_017,
        "ad71af8dff94be3131cb955c8ce188d888fb2838bf7e9a4b66be7a6a95d77226",
    ),
})


@dataclass(frozen=True)
class SourceMetadata:
    pglib_release: str
    upstream_commit: str
    source_file: str
    source_url: str
    source_size_bytes: int
    source_sha256: str
    data_license: str
    license_url: str
    modified_data: bool
    transformation: str


@dataclass(frozen=True)
class ImportReport:
    source_bus_count: int
    source_generator_count: int
    source_branch_count: int
    excluded_type4_bus_ids: tuple[int, ...]
    excluded_generator_rows: tuple[int, ...]
    excluded_branch_rows: tuple[int, ...]


@dataclass(frozen=True)
class Bus:
    source_row: int
    bus_id: int
    bus_type: int
    pd_mw: float
    qd_mvar: float
    gs_mw: float
    bs_mvar: float
    area: int
    vm_pu: float
    va_deg: float
    base_kv: float
    zone: int
    vmax_pu: float
    vmin_pu: float
    source_values: tuple[float, ...]


@dataclass(frozen=True)
class Generator:
    source_row: int
    generator_id: str
    bus_id: int
    pg_mw: float
    qg_mvar: float
    qmax_mvar: float
    qmin_mvar: float
    vg_pu: float
    mbase_mva: float
    status: int
    pmax_mw: float
    pmin_mw: float
    source_values: tuple[float, ...]


@dataclass(frozen=True)
class Branch:
    source_row: int
    asset_id: str
    from_bus: int
    to_bus: int
    resistance_pu: float
    reactance_pu: float
    charging_pu: float
    rate_a_mva: float
    rate_b_mva: float
    rate_c_mva: float
    tap_ratio: float
    shift_deg: float
    status: int
    angle_min_deg: float
    angle_max_deg: float
    source_values: tuple[float, ...]


@dataclass(frozen=True)
class PowerCase:
    schema_version: int
    case_id: str
    base_mva: float
    buses: tuple[Bus, ...]
    generators: tuple[Generator, ...]
    branches: tuple[Branch, ...]
    source: SourceMetadata
    import_report: ImportReport
    omitted_sections: tuple[str, ...]
    retained_ac_only_fields: tuple[str, ...]

    def bus_by_id(self) -> dict[int, Bus]:
        return {bus.bus_id: bus for bus in self.buses}

    def branch_by_asset_id(self) -> dict[str, Branch]:
        return {branch.asset_id: branch for branch in self.branches}


_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
_FUNCTION = re.compile(
    r"function\s+mpc\s*=\s*(?P<name>[A-Za-z][A-Za-z0-9_]*)\s*\Z"
)
_VERSION = re.compile(r"mpc\.version\s*=\s*'2'\s*;\s*\Z")
_BASE_MVA = re.compile(rf"mpc\.baseMVA\s*=\s*({_NUMBER.pattern})\s*;\s*\Z")
_MATRIX_START = re.compile(r"mpc\.(areas|bus|gen|gencost|branch)\s*=\s*\[\s*\Z")
_COLUMN_COUNTS = {"areas": 2, "bus": 13, "gen": 10, "branch": 13}


def _duplicate_key_guard(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def _strict_fields(value: Mapping[str, Any], expected: set[str], context: str) -> None:
    missing = sorted(expected - set(value))
    unknown = sorted(set(value) - expected)
    if missing:
        raise KeyError(f"{context}.{missing[0]}")
    if unknown:
        raise ValueError(f"{context} has unknown field: {unknown[0]}")


def _as_int(value: Any, context: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{context} must be an integer")
    if not math.isfinite(float(value)) or float(value) != int(value):
        raise ValueError(f"{context} must be a finite integer")
    return int(value)


def _as_float(value: Any, context: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{context} must be numeric")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{context} must be finite")
    return result


def _as_str(value: Any, context: str) -> str:
    if not isinstance(value, str) or not value:
        raise TypeError(f"{context} must be a nonempty string")
    return value


def _parse_numeric_row(line: str, section: str, line_number: int) -> tuple[float, ...]:
    stripped = line.strip()
    if not stripped.endswith(";"):
        raise ValueError(f"{section} row at line {line_number} must end with ';'")
    body = stripped[:-1].strip()
    fields = body.split()
    if not fields or any(_NUMBER.fullmatch(field) is None for field in fields):
        raise ValueError(f"{section} row at line {line_number} is not strictly numeric")
    values = tuple(float(field) for field in fields)
    if any(not math.isfinite(value) for value in values):
        raise ValueError(f"{section} row at line {line_number} must be finite")
    expected = _COLUMN_COUNTS.get(section)
    if expected is not None and len(values) != expected:
        raise ValueError(
            f"{section} row at line {line_number} has {len(values)} columns; expected {expected}"
        )
    return values


def _parse_matpower_v2(
    text: str, *, expected_function_name: str | None = None
) -> tuple[float, dict[str, tuple[tuple[float, ...], ...]]]:
    """Parse the small numeric MATPOWER v2 subset without executing source code."""

    function_name: str | None = None
    version_seen = False
    base_mva: float | None = None
    matrices: dict[str, tuple[tuple[float, ...], ...]] = {}
    active: str | None = None
    rows: list[tuple[float, ...]] = []

    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        # MATLAB comments are metadata only; discard them before recognizing the
        # deliberately tiny assignment grammar (including API row annotations).
        line = raw_line.split("%", 1)[0].strip()
        if not line:
            continue
        if active is not None:
            if line == "];":
                if active in matrices:
                    raise ValueError(f"duplicate MATPOWER section: {active}")
                matrices[active] = tuple(rows)
                active = None
                rows = []
            else:
                rows.append(_parse_numeric_row(line, active, line_number))
            continue
        function_match = _FUNCTION.fullmatch(line)
        if function_match:
            if function_name is not None:
                raise ValueError("duplicate MATPOWER function declaration")
            function_name = function_match.group("name")
            continue
        if _VERSION.fullmatch(line):
            if version_seen:
                raise ValueError("duplicate mpc.version assignment")
            version_seen = True
            continue
        base_match = _BASE_MVA.fullmatch(line)
        if base_match:
            if base_mva is not None:
                raise ValueError("duplicate mpc.baseMVA assignment")
            base_mva = float(base_match.group(1))
            continue
        matrix_match = _MATRIX_START.fullmatch(line)
        if matrix_match:
            active = matrix_match.group(1)
            rows = []
            continue
        raise ValueError(f"unsupported MATPOWER statement at line {line_number}: {line}")

    if active is not None:
        raise ValueError(f"unterminated MATPOWER section: {active}")
    if function_name is None:
        raise ValueError("missing MATPOWER function declaration")
    if expected_function_name is not None and function_name != expected_function_name:
        raise ValueError(
            "MATPOWER function mismatch: "
            f"expected {expected_function_name!r}, found {function_name!r}"
        )
    if not version_seen:
        raise ValueError("missing or unsupported mpc.version; expected '2'")
    if base_mva is None or not math.isfinite(base_mva) or base_mva <= 0.0:
        raise ValueError("mpc.baseMVA must be positive and finite")
    required = {"bus", "gen", "gencost", "branch"}
    missing = sorted(required - set(matrices))
    if missing:
        raise KeyError(f"missing MATPOWER section: {missing[0]}")
    if len(matrices["gencost"]) != len(matrices["gen"]):
        raise ValueError("gencost row count must equal generator row count")
    return base_mva, matrices


def _integer_column(value: float, context: str) -> int:
    if value != int(value):
        raise ValueError(f"{context} must be integral")
    return int(value)


def _validate_pglib_header(text: str, pin: PinnedSource) -> None:
    missing = tuple(marker for marker in pin.header_markers if marker not in text)
    if missing:
        raise ValueError(f"PGLib header marker mismatch: {missing[0]!r}")


def _build_case(
    *,
    base_mva: float,
    matrices: Mapping[str, Sequence[tuple[float, ...]]],
    pin: PinnedSource,
) -> PowerCase:
    source_bus_rows = matrices["bus"]
    source_counts = (
        len(source_bus_rows),
        len(matrices["gen"]),
        len(matrices["branch"]),
    )
    if source_counts != pin.expected_source_counts:
        raise ValueError(
            "MATPOWER source dimensions do not match the pinned case contract: "
            f"expected {pin.expected_source_counts}, found {source_counts}"
        )
    bus_ids = [_integer_column(row[0], f"bus[{i}].bus_id") for i, row in enumerate(source_bus_rows, 1)]
    if len(set(bus_ids)) != len(bus_ids):
        raise ValueError("duplicate bus IDs")
    source_bus_set = set(bus_ids)
    excluded_bus_ids = {
        _integer_column(row[0], f"bus[{i}].bus_id")
        for i, row in enumerate(source_bus_rows, 1)
        if _integer_column(row[1], f"bus[{i}].bus_type") == 4
    }

    buses: list[Bus] = []
    for source_row, row in enumerate(source_bus_rows, 1):
        bus_id = _integer_column(row[0], f"bus[{source_row}].bus_id")
        bus_type = _integer_column(row[1], f"bus[{source_row}].bus_type")
        if bus_type not in {1, 2, 3, 4}:
            raise ValueError(f"bus[{source_row}].bus_type must be 1, 2, 3, or 4")
        if bus_id in excluded_bus_ids:
            continue
        if row[2] < 0.0:
            raise ValueError(f"bus[{source_row}].Pd must be nonnegative for G3")
        if row[4] != 0.0:
            raise ValueError(f"bus[{source_row}].Gs must be zero for G3")
        if row[9] <= 0.0:
            raise ValueError(f"bus[{source_row}].baseKV must be positive")
        if row[11] < row[12]:
            raise ValueError(f"bus[{source_row}] has Vmax below Vmin")
        buses.append(
            Bus(
                source_row=source_row,
                bus_id=bus_id,
                bus_type=bus_type,
                pd_mw=row[2],
                qd_mvar=row[3],
                gs_mw=row[4],
                bs_mvar=row[5],
                area=_integer_column(row[6], f"bus[{source_row}].area"),
                vm_pu=row[7],
                va_deg=row[8],
                base_kv=row[9],
                zone=_integer_column(row[10], f"bus[{source_row}].zone"),
                vmax_pu=row[11],
                vmin_pu=row[12],
                source_values=tuple(row),
            )
        )

    retained_bus_ids = {bus.bus_id for bus in buses}
    generators: list[Generator] = []
    excluded_generator_rows: list[int] = []
    generator_ordinal: dict[int, int] = {}
    for source_row, row in enumerate(matrices["gen"], 1):
        bus_id = _integer_column(row[0], f"gen[{source_row}].bus_id")
        if bus_id not in source_bus_set:
            raise ValueError(f"gen[{source_row}] references unknown bus {bus_id}")
        if bus_id in excluded_bus_ids:
            excluded_generator_rows.append(source_row)
            continue
        status = _integer_column(row[7], f"gen[{source_row}].status")
        if status not in {0, 1}:
            raise ValueError(f"gen[{source_row}].status must be 0 or 1")
        if row[8] < 0.0 or row[9] > row[8]:
            raise ValueError(f"gen[{source_row}] has invalid Pmin/Pmax")
        generator_ordinal[bus_id] = generator_ordinal.get(bus_id, 0) + 1
        generators.append(
            Generator(
                source_row=source_row,
                generator_id=(
                    f"{pin.stable_id_prefix}_gen{source_row:03d}_bus{bus_id}_"
                    f"g{generator_ordinal[bus_id]:02d}"
                ),
                bus_id=bus_id,
                pg_mw=row[1],
                qg_mvar=row[2],
                qmax_mvar=row[3],
                qmin_mvar=row[4],
                vg_pu=row[5],
                mbase_mva=row[6],
                status=status,
                pmax_mw=row[8],
                pmin_mw=row[9],
                source_values=tuple(row),
            )
        )

    branches: list[Branch] = []
    excluded_branch_rows: list[int] = []
    corridor_ordinal: dict[tuple[int, int], int] = {}
    for source_row, row in enumerate(matrices["branch"], 1):
        from_bus = _integer_column(row[0], f"branch[{source_row}].from_bus")
        to_bus = _integer_column(row[1], f"branch[{source_row}].to_bus")
        if from_bus == to_bus:
            raise ValueError(f"branch[{source_row}] cannot be a self-loop")
        if from_bus not in source_bus_set or to_bus not in source_bus_set:
            raise ValueError(f"branch[{source_row}] references an unknown bus")
        if from_bus in excluded_bus_ids or to_bus in excluded_bus_ids:
            excluded_branch_rows.append(source_row)
            continue
        if row[3] == 0.0:
            raise ValueError(f"branch[{source_row}].x must be nonzero")
        if any(value < 0.0 for value in row[5:8]):
            raise ValueError(f"branch[{source_row}] ratings must be nonnegative")
        if row[8] < 0.0:
            raise ValueError(f"branch[{source_row}].tap must be nonnegative")
        status = _integer_column(row[10], f"branch[{source_row}].status")
        if status not in {0, 1}:
            raise ValueError(f"branch[{source_row}].status must be 0 or 1")
        if row[11] > row[12]:
            raise ValueError(f"branch[{source_row}] has angle_min above angle_max")
        corridor = tuple(sorted((from_bus, to_bus)))
        corridor_ordinal[corridor] = corridor_ordinal.get(corridor, 0) + 1
        circuit = corridor_ordinal[corridor]
        asset_id = (
            f"{pin.stable_id_prefix}_br{source_row:03d}_{corridor[0]}-"
            f"{corridor[1]}_c{circuit:02d}"
        )
        branches.append(
            Branch(
                source_row=source_row,
                asset_id=asset_id,
                from_bus=from_bus,
                to_bus=to_bus,
                resistance_pu=row[2],
                reactance_pu=row[3],
                charging_pu=row[4],
                rate_a_mva=row[5],
                rate_b_mva=row[6],
                rate_c_mva=row[7],
                tap_ratio=row[8],
                shift_deg=row[9],
                status=status,
                angle_min_deg=row[11],
                angle_max_deg=row[12],
                source_values=tuple(row),
            )
        )

    if {bus.bus_id for bus in buses} != retained_bus_ids:
        raise AssertionError("retained bus map changed during import")
    return PowerCase(
        schema_version=SCHEMA_VERSION,
        case_id=pin.case_id,
        base_mva=base_mva,
        buses=tuple(buses),
        generators=tuple(generators),
        branches=tuple(branches),
        source=SourceMetadata(
            pglib_release=PGLIB_RELEASE,
            upstream_commit=PGLIB_COMMIT,
            source_file=pin.source_file,
            source_url=pin.source_url,
            source_size_bytes=pin.source_size_bytes,
            source_sha256=pin.source_sha256,
            data_license="CC BY 4.0",
            license_url=CC_BY_4_0,
            modified_data=True,
            transformation=pin.transformation,
        ),
        import_report=ImportReport(
            source_bus_count=len(source_bus_rows),
            source_generator_count=len(matrices["gen"]),
            source_branch_count=len(matrices["branch"]),
            excluded_type4_bus_ids=tuple(sorted(excluded_bus_ids)),
            excluded_generator_rows=tuple(excluded_generator_rows),
            excluded_branch_rows=tuple(excluded_branch_rows),
        ),
        omitted_sections=pin.omitted_sections,
        retained_ac_only_fields=RETAINED_AC_ONLY_FIELDS,
    )


def convert_pglib_matpower_case(source: Path, expected_sha256: str) -> PowerCase:
    """Convert one approved, checksum-pinned PGLib MATPOWER source to records."""

    expected = expected_sha256.lower()
    pin = PINNED_SOURCES.get(expected)
    if pin is None:
        raise ValueError(f"unapproved PGLib source SHA-256: {expected_sha256}")
    raw = source.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {source.name}: expected {expected}, got {actual}")
    if len(raw) != pin.source_size_bytes:
        raise ValueError(
            f"byte-size mismatch for {source.name}: expected {pin.source_size_bytes}, got {len(raw)}"
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"{source.name} is not UTF-8") from error
    _validate_pglib_header(text, pin)
    base_mva, matrices = _parse_matpower_v2(
        text, expected_function_name=pin.function_name
    )
    return _build_case(base_mva=base_mva, matrices=matrices, pin=pin)


def power_case_to_dict(case: PowerCase) -> dict[str, Any]:
    """Return the canonical JSON-compatible representation of a power case."""

    return asdict(case)


def render_power_case_fixture(case: PowerCase) -> bytes:
    """Render a deterministic UTF-8 fixture with one trailing newline."""

    return (
        json.dumps(
            power_case_to_dict(case),
            ensure_ascii=False,
            allow_nan=False,
            indent=2,
            sort_keys=True,
        )
        + "\n"
    ).encode("utf-8")


def validate_power_case_fixture_integrity(
    path: Path, case: PowerCase
) -> tuple[int, str]:
    """Recheck a loaded fixture against its frozen derived byte contract."""

    expected = PINNED_DERIVED_FIXTURES.get(case.source.source_sha256)
    if expected is None:
        raise ValueError("power case does not identify an approved derived fixture")
    expected_name, expected_size, expected_sha256 = expected
    fixture_bytes = path.read_bytes()
    actual_sha256 = hashlib.sha256(fixture_bytes).hexdigest()
    if path.name != expected_name:
        raise ValueError(
            f"fixture filename mismatch: expected {expected_name!r}, found {path.name!r}"
        )
    if len(fixture_bytes) != expected_size or actual_sha256 != expected_sha256:
        raise ValueError(
            "derived fixture integrity mismatch for "
            f"{path.name}: expected {expected_size} bytes/{expected_sha256}, "
            f"found {len(fixture_bytes)} bytes/{actual_sha256}"
        )
    return len(fixture_bytes), actual_sha256


_ROOT_FIELDS = {
    "schema_version",
    "case_id",
    "base_mva",
    "buses",
    "generators",
    "branches",
    "source",
    "import_report",
    "omitted_sections",
    "retained_ac_only_fields",
}


def _record_sequence(value: Any, context: str) -> list[Mapping[str, Any]]:
    if not isinstance(value, list):
        raise TypeError(f"{context} must be an array")
    if any(not isinstance(item, dict) for item in value):
        raise TypeError(f"{context} entries must be objects")
    return value


def _string_tuple(value: Any, context: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise TypeError(f"{context} must be an array")
    result = tuple(_as_str(item, f"{context}[{index}]") for index, item in enumerate(value))
    if len(set(result)) != len(result):
        raise ValueError(f"{context} contains duplicate values")
    return result


def _float_tuple(value: Any, length: int, context: str) -> tuple[float, ...]:
    if not isinstance(value, list) or len(value) != length:
        raise ValueError(f"{context} must contain exactly {length} numeric values")
    return tuple(_as_float(item, f"{context}[{i}]") for i, item in enumerate(value))


def load_power_case(path: Path) -> PowerCase:
    """Load and strictly validate a deterministic typed power-case fixture."""

    fixture_bytes = path.read_bytes()
    raw = json.loads(
        fixture_bytes.decode("utf-8"), object_pairs_hook=_duplicate_key_guard
    )
    if not isinstance(raw, dict):
        raise TypeError("root must be an object")
    _strict_fields(raw, _ROOT_FIELDS, "root")
    if _as_int(raw["schema_version"], "root.schema_version") != SCHEMA_VERSION:
        raise ValueError(f"root.schema_version must equal {SCHEMA_VERSION}")

    source_raw = raw["source"]
    if not isinstance(source_raw, dict):
        raise TypeError("root.source must be an object")
    source_fields = set(SourceMetadata.__dataclass_fields__)
    _strict_fields(source_raw, source_fields, "root.source")
    source = SourceMetadata(
        pglib_release=_as_str(source_raw["pglib_release"], "root.source.pglib_release"),
        upstream_commit=_as_str(source_raw["upstream_commit"], "root.source.upstream_commit"),
        source_file=_as_str(source_raw["source_file"], "root.source.source_file"),
        source_url=_as_str(source_raw["source_url"], "root.source.source_url"),
        source_size_bytes=_as_int(source_raw["source_size_bytes"], "root.source.source_size_bytes"),
        source_sha256=_as_str(source_raw["source_sha256"], "root.source.source_sha256"),
        data_license=_as_str(source_raw["data_license"], "root.source.data_license"),
        license_url=_as_str(source_raw["license_url"], "root.source.license_url"),
        modified_data=source_raw["modified_data"],
        transformation=_as_str(source_raw["transformation"], "root.source.transformation"),
    )
    if not isinstance(source.modified_data, bool):
        raise TypeError("root.source.modified_data must be a boolean")
    pin = PINNED_SOURCES.get(source.source_sha256)
    if pin is None:
        raise ValueError("root.source.source_sha256 is not an approved pin")
    expected_source = {
        "pglib_release": PGLIB_RELEASE,
        "upstream_commit": PGLIB_COMMIT,
        "source_file": pin.source_file,
        "source_url": pin.source_url,
        "source_size_bytes": pin.source_size_bytes,
        "data_license": "CC BY 4.0",
        "license_url": CC_BY_4_0,
        "modified_data": True,
        "transformation": pin.transformation,
    }
    for key, expected in expected_source.items():
        if getattr(source, key) != expected:
            raise ValueError(f"root.source.{key} does not match the pinned source contract")

    report_raw = raw["import_report"]
    if not isinstance(report_raw, dict):
        raise TypeError("root.import_report must be an object")
    report_fields = set(ImportReport.__dataclass_fields__)
    _strict_fields(report_raw, report_fields, "root.import_report")
    int_tuple = lambda key: tuple(  # noqa: E731 - compact strict decoder helper
        _as_int(item, f"root.import_report.{key}[{i}]")
        for i, item in enumerate(report_raw[key])
    )
    for key in ("excluded_type4_bus_ids", "excluded_generator_rows", "excluded_branch_rows"):
        if not isinstance(report_raw[key], list):
            raise TypeError(f"root.import_report.{key} must be an array")
    report = ImportReport(
        source_bus_count=_as_int(report_raw["source_bus_count"], "root.import_report.source_bus_count"),
        source_generator_count=_as_int(report_raw["source_generator_count"], "root.import_report.source_generator_count"),
        source_branch_count=_as_int(report_raw["source_branch_count"], "root.import_report.source_branch_count"),
        excluded_type4_bus_ids=int_tuple("excluded_type4_bus_ids"),
        excluded_generator_rows=int_tuple("excluded_generator_rows"),
        excluded_branch_rows=int_tuple("excluded_branch_rows"),
    )

    buses: list[Bus] = []
    bus_fields = set(Bus.__dataclass_fields__)
    for index, item in enumerate(_record_sequence(raw["buses"], "root.buses")):
        context = f"root.buses[{index}]"
        _strict_fields(item, bus_fields, context)
        buses.append(
            Bus(
                source_row=_as_int(item["source_row"], f"{context}.source_row"),
                bus_id=_as_int(item["bus_id"], f"{context}.bus_id"),
                bus_type=_as_int(item["bus_type"], f"{context}.bus_type"),
                pd_mw=_as_float(item["pd_mw"], f"{context}.pd_mw"),
                qd_mvar=_as_float(item["qd_mvar"], f"{context}.qd_mvar"),
                gs_mw=_as_float(item["gs_mw"], f"{context}.gs_mw"),
                bs_mvar=_as_float(item["bs_mvar"], f"{context}.bs_mvar"),
                area=_as_int(item["area"], f"{context}.area"),
                vm_pu=_as_float(item["vm_pu"], f"{context}.vm_pu"),
                va_deg=_as_float(item["va_deg"], f"{context}.va_deg"),
                base_kv=_as_float(item["base_kv"], f"{context}.base_kv"),
                zone=_as_int(item["zone"], f"{context}.zone"),
                vmax_pu=_as_float(item["vmax_pu"], f"{context}.vmax_pu"),
                vmin_pu=_as_float(item["vmin_pu"], f"{context}.vmin_pu"),
                source_values=_float_tuple(item["source_values"], 13, f"{context}.source_values"),
            )
        )

    generators: list[Generator] = []
    gen_fields = set(Generator.__dataclass_fields__)
    for index, item in enumerate(_record_sequence(raw["generators"], "root.generators")):
        context = f"root.generators[{index}]"
        _strict_fields(item, gen_fields, context)
        generators.append(
            Generator(
                source_row=_as_int(item["source_row"], f"{context}.source_row"),
                generator_id=_as_str(item["generator_id"], f"{context}.generator_id"),
                bus_id=_as_int(item["bus_id"], f"{context}.bus_id"),
                pg_mw=_as_float(item["pg_mw"], f"{context}.pg_mw"),
                qg_mvar=_as_float(item["qg_mvar"], f"{context}.qg_mvar"),
                qmax_mvar=_as_float(item["qmax_mvar"], f"{context}.qmax_mvar"),
                qmin_mvar=_as_float(item["qmin_mvar"], f"{context}.qmin_mvar"),
                vg_pu=_as_float(item["vg_pu"], f"{context}.vg_pu"),
                mbase_mva=_as_float(item["mbase_mva"], f"{context}.mbase_mva"),
                status=_as_int(item["status"], f"{context}.status"),
                pmax_mw=_as_float(item["pmax_mw"], f"{context}.pmax_mw"),
                pmin_mw=_as_float(item["pmin_mw"], f"{context}.pmin_mw"),
                source_values=_float_tuple(item["source_values"], 10, f"{context}.source_values"),
            )
        )

    branches: list[Branch] = []
    branch_fields = set(Branch.__dataclass_fields__)
    for index, item in enumerate(_record_sequence(raw["branches"], "root.branches")):
        context = f"root.branches[{index}]"
        _strict_fields(item, branch_fields, context)
        branches.append(
            Branch(
                source_row=_as_int(item["source_row"], f"{context}.source_row"),
                asset_id=_as_str(item["asset_id"], f"{context}.asset_id"),
                from_bus=_as_int(item["from_bus"], f"{context}.from_bus"),
                to_bus=_as_int(item["to_bus"], f"{context}.to_bus"),
                resistance_pu=_as_float(item["resistance_pu"], f"{context}.resistance_pu"),
                reactance_pu=_as_float(item["reactance_pu"], f"{context}.reactance_pu"),
                charging_pu=_as_float(item["charging_pu"], f"{context}.charging_pu"),
                rate_a_mva=_as_float(item["rate_a_mva"], f"{context}.rate_a_mva"),
                rate_b_mva=_as_float(item["rate_b_mva"], f"{context}.rate_b_mva"),
                rate_c_mva=_as_float(item["rate_c_mva"], f"{context}.rate_c_mva"),
                tap_ratio=_as_float(item["tap_ratio"], f"{context}.tap_ratio"),
                shift_deg=_as_float(item["shift_deg"], f"{context}.shift_deg"),
                status=_as_int(item["status"], f"{context}.status"),
                angle_min_deg=_as_float(item["angle_min_deg"], f"{context}.angle_min_deg"),
                angle_max_deg=_as_float(item["angle_max_deg"], f"{context}.angle_max_deg"),
                source_values=_float_tuple(item["source_values"], 13, f"{context}.source_values"),
            )
        )

    case = PowerCase(
        schema_version=SCHEMA_VERSION,
        case_id=_as_str(raw["case_id"], "root.case_id"),
        base_mva=_as_float(raw["base_mva"], "root.base_mva"),
        buses=tuple(buses),
        generators=tuple(generators),
        branches=tuple(branches),
        source=source,
        import_report=report,
        omitted_sections=_string_tuple(raw["omitted_sections"], "root.omitted_sections"),
        retained_ac_only_fields=_string_tuple(
            raw["retained_ac_only_fields"], "root.retained_ac_only_fields"
        ),
    )
    _validate_loaded_case(case, pin)
    validate_power_case_fixture_integrity(path, case)
    return case


def _validate_loaded_case(case: PowerCase, pin: PinnedSource) -> None:
    if case.case_id != pin.case_id:
        raise ValueError("root.case_id does not match the pinned source")
    if case.base_mva <= 0.0:
        raise ValueError("root.base_mva must be positive")
    if case.omitted_sections != pin.omitted_sections:
        raise ValueError("root.omitted_sections does not match the pinned source contract")
    if case.retained_ac_only_fields != RETAINED_AC_ONLY_FIELDS:
        raise ValueError("root.retained_ac_only_fields does not match the typed fixture contract")
    source_counts = (
        case.import_report.source_bus_count,
        case.import_report.source_generator_count,
        case.import_report.source_branch_count,
    )
    if source_counts != pin.expected_source_counts:
        raise ValueError("import_report source counts do not match the pinned source")
    for field_name in (
        "excluded_type4_bus_ids",
        "excluded_generator_rows",
        "excluded_branch_rows",
    ):
        values = getattr(case.import_report, field_name)
        if values != tuple(sorted(values)) or len(values) != len(set(values)):
            raise ValueError(f"import_report {field_name} must be sorted and unique")
        if any(value <= 0 for value in values):
            raise ValueError(f"import_report {field_name} must contain positive integers")
    if len(case.buses) + len(case.import_report.excluded_type4_bus_ids) != case.import_report.source_bus_count:
        raise ValueError("import_report source bus count is inconsistent")
    if len(case.generators) + len(case.import_report.excluded_generator_rows) != case.import_report.source_generator_count:
        raise ValueError("import_report source generator count is inconsistent")
    if len(case.branches) + len(case.import_report.excluded_branch_rows) != case.import_report.source_branch_count:
        raise ValueError("import_report source branch count is inconsistent")
    bus_ids = [bus.bus_id for bus in case.buses]
    if len(set(bus_ids)) != len(bus_ids):
        raise ValueError("duplicate bus IDs")
    bus_rows = [bus.source_row for bus in case.buses]
    if bus_rows != sorted(bus_rows) or len(set(bus_rows)) != len(bus_rows):
        raise ValueError("bus source rows must be strictly ordered")
    bus_set = set(bus_ids)
    generator_ids = [generator.generator_id for generator in case.generators]
    if len(set(generator_ids)) != len(generator_ids):
        raise ValueError("duplicate generator IDs")
    branch_ids = [branch.asset_id for branch in case.branches]
    if len(set(branch_ids)) != len(branch_ids):
        raise ValueError("duplicate branch asset IDs")
    for bus in case.buses:
        if (
            bus.source_row <= 0
            or bus.bus_type not in {1, 2, 3}
            or bus.pd_mw < 0.0
            or bus.gs_mw != 0.0
            or bus.base_kv <= 0.0
            or bus.vmax_pu < bus.vmin_pu
        ):
            raise ValueError(f"invalid retained bus {bus.bus_id}")
        named_bus_row = (
            float(bus.bus_id),
            float(bus.bus_type),
            bus.pd_mw,
            bus.qd_mvar,
            bus.gs_mw,
            bus.bs_mvar,
            float(bus.area),
            bus.vm_pu,
            bus.va_deg,
            bus.base_kv,
            float(bus.zone),
            bus.vmax_pu,
            bus.vmin_pu,
        )
        if bus.source_values != named_bus_row:
            raise ValueError(f"bus {bus.bus_id} named values disagree with source_values")
    generator_rows = [generator.source_row for generator in case.generators]
    if generator_rows != sorted(generator_rows) or len(set(generator_rows)) != len(generator_rows):
        raise ValueError("generator source rows must be strictly ordered")
    generator_ordinal: dict[int, int] = {}
    for generator in case.generators:
        if generator.bus_id not in bus_set:
            raise ValueError(f"generator {generator.generator_id} references unknown bus")
        if (
            generator.source_row <= 0
            or generator.status not in {0, 1}
            or generator.mbase_mva <= 0.0
            or generator.pmax_mw < 0.0
            or generator.pmin_mw > generator.pmax_mw
        ):
            raise ValueError(f"invalid generator {generator.generator_id}")
        generator_ordinal[generator.bus_id] = generator_ordinal.get(generator.bus_id, 0) + 1
        expected_id = (
            f"{pin.stable_id_prefix}_gen{generator.source_row:03d}_bus{generator.bus_id}_"
            f"g{generator_ordinal[generator.bus_id]:02d}"
        )
        if generator.generator_id != expected_id:
            raise ValueError(f"generator {generator.generator_id} has an invalid stable ID")
        named_generator_row = (
            float(generator.bus_id),
            generator.pg_mw,
            generator.qg_mvar,
            generator.qmax_mvar,
            generator.qmin_mvar,
            generator.vg_pu,
            generator.mbase_mva,
            float(generator.status),
            generator.pmax_mw,
            generator.pmin_mw,
        )
        if generator.source_values != named_generator_row:
            raise ValueError(f"generator {generator.generator_id} disagrees with source_values")
    branch_rows = [branch.source_row for branch in case.branches]
    if branch_rows != sorted(branch_rows) or len(set(branch_rows)) != len(branch_rows):
        raise ValueError("branch source rows must be strictly ordered")
    corridor_ordinal: dict[tuple[int, int], int] = {}
    for branch in case.branches:
        if branch.from_bus not in bus_set or branch.to_bus not in bus_set:
            raise ValueError(f"branch {branch.asset_id} references unknown bus")
        if (
            branch.source_row <= 0
            or branch.from_bus == branch.to_bus
            or branch.status not in {0, 1}
            or branch.reactance_pu == 0.0
        ):
            raise ValueError(f"invalid branch {branch.asset_id}")
        if (
            branch.rate_a_mva < 0.0
            or branch.rate_b_mva < 0.0
            or branch.rate_c_mva < 0.0
            or branch.tap_ratio < 0.0
        ):
            raise ValueError(f"invalid branch limits for {branch.asset_id}")
        if branch.angle_min_deg > branch.angle_max_deg:
            raise ValueError(f"invalid angle limits for {branch.asset_id}")
        corridor = tuple(sorted((branch.from_bus, branch.to_bus)))
        corridor_ordinal[corridor] = corridor_ordinal.get(corridor, 0) + 1
        expected_id = (
            f"{pin.stable_id_prefix}_br{branch.source_row:03d}_{corridor[0]}-{corridor[1]}_"
            f"c{corridor_ordinal[corridor]:02d}"
        )
        if branch.asset_id != expected_id:
            raise ValueError(f"branch {branch.asset_id} has an invalid stable ID")
        named_branch_row = (
            float(branch.from_bus),
            float(branch.to_bus),
            branch.resistance_pu,
            branch.reactance_pu,
            branch.charging_pu,
            branch.rate_a_mva,
            branch.rate_b_mva,
            branch.rate_c_mva,
            branch.tap_ratio,
            branch.shift_deg,
            float(branch.status),
            branch.angle_min_deg,
            branch.angle_max_deg,
        )
        if branch.source_values != named_branch_row:
            raise ValueError(f"branch {branch.asset_id} disagrees with source_values")

"""Pure S2b update planning for Cut-Invariant.

This module intentionally does not launch DIAMOND, BLAST+, Slurm, or any other
search job.  It computes the both-axis S2b sets, refusal checks, and replay
shape needed by an executor.  Sibling modules are imported lazily so this file
can be implemented while the rest of ``cutinv`` is still being written.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from typing import Iterable, Mapping, MutableMapping, Sequence


RHO_Q = (16, 31)
RHO_E = (48, 36)


class UpdateRefusal(ValueError):
    """Raised when an update request must refuse before any search starts."""

    def __init__(self, reason: str, detail: str | None = None) -> None:
        self.reason = reason
        self.detail = detail
        message = reason if detail is None else f"{reason}: {detail}"
        super().__init__(message)


@dataclass(frozen=True)
class Record:
    """Minimal FASTA record used when ``cutinv.records`` is unavailable."""

    accession: str
    sequence: bytes


@dataclass(frozen=True)
class IdentityDelta:
    """Identity delta for one ordered record axis."""

    minus: frozenset[int]
    plus: frozenset[int]
    modified_plus: frozenset[int]
    modified_minus: frozenset[int]

    @property
    def modified_record_count(self) -> int:
        return len(self.modified_plus)


@dataclass(frozen=True)
class DiscoveryPlan:
    """The two discovery arms required by the S2b rule."""

    subset_query_indices: tuple[int, ...]
    subset_reference_indices: tuple[int, ...]
    full_query_indices: tuple[int, ...]
    full_reference_indices: tuple[int, ...]
    dbsize: int

    @property
    def run_subset_discovery(self) -> bool:
        return bool(self.subset_query_indices and self.subset_reference_indices)

    @property
    def run_full_discovery(self) -> bool:
        return bool(self.full_query_indices and self.full_reference_indices)


@dataclass(frozen=True)
class ReplayPlan:
    """One replay group: primary queries plus halo context against candidates."""

    group_index: int
    primary_query_indices: tuple[int, ...]
    context_query_indices: tuple[int, ...]
    candidate_reference_indices: tuple[int, ...]
    context_reference_indices: tuple[int, ...]
    dbsize: int


@dataclass(frozen=True)
class UpdatePlan:
    """Complete pure plan for a Cut-Invariant update."""

    engine: str
    groups: int
    tau: int
    dbsize: int
    reference_delta: IdentityDelta
    query_delta: IdentityDelta
    reference_halo_delta_plus: frozenset[int]
    reference_neighborhood_delta_minus: frozenset[int]
    changed_query_indices: frozenset[int]
    delta_query_indices: frozenset[int]
    discovery: DiscoveryPlan
    replay_groups: tuple[ReplayPlan, ...] = ()
    manifest_fields: Mapping[str, int | bool | str] = field(default_factory=dict)


@dataclass(frozen=True)
class UpdateRequest:
    """Inputs for S2b planning.

    ``tau`` is checked before any discovery or replay can be admitted.  The
    command layer should pass the stored publication tripwire value here.
    """

    engine: str
    old_query: str | Path
    new_query: str | Path
    old_reference: str | Path
    new_reference: str | Path
    groups: int
    tau: int = 0


def plan_update(request: UpdateRequest) -> UpdatePlan:
    """Read FASTA inputs and return a pure both-axis S2b update plan."""

    refuse_before_search(request)
    q0 = read_fasta(request.old_query)
    q1 = read_fasta(request.new_query)
    e0 = read_fasta(request.old_reference)
    e1 = read_fasta(request.new_reference)
    return build_update_plan(
        q0=q0,
        q1=q1,
        e0=e0,
        e1=e1,
        groups=request.groups,
        engine=request.engine,
        tau=request.tau,
    )


def refuse_before_search(request: UpdateRequest) -> None:
    """Apply update refusals before any search subprocess is started."""

    if request.tau != 0:
        raise UpdateRefusal(
            "refusal.nonzero_tripwire_tau",
            "publication must refuse rather than emit a body when tau != 0",
        )
    if request.engine not in {"diamond", "blast"}:
        raise UpdateRefusal(
            "refusal.command_outside_qualified_set",
            f"unsupported update engine {request.engine!r}",
        )
    if request.groups <= 0:
        raise UpdateRefusal("refusal.invalid_groups", "groups must be positive")

    # If the contract module exists, let it apply any command-level checks it
    # knows about.  Missing sibling modules are expected during staged builds.
    try:
        from . import contract as contract_module  # type: ignore
    except ImportError:
        return

    checker = getattr(contract_module, "refuse_before_search", None)
    if checker is not None:
        checker(request)


def build_update_plan(
    *,
    q0: Sequence[object],
    q1: Sequence[object],
    e0: Sequence[object],
    e1: Sequence[object],
    groups: int,
    engine: str = "diamond",
    tau: int = 0,
) -> UpdatePlan:
    """Build the S2b plan from already-loaded records.

    The plan records that every discovery and replay must use ``--dbsize`` equal
    to ``L(E1)``.  Old output rows are never a publishable body; they may only be
    read later for target identifiers.
    """

    request = UpdateRequest(
        engine=engine,
        old_query="",
        new_query="",
        old_reference="",
        new_reference="",
        groups=groups,
        tau=tau,
    )
    refuse_before_search(request)

    reference_delta = identity_delta(e0, e1)
    query_delta = identity_delta(q0, q1)
    dbsize = total_letters(e1)

    delta_plus = set(reference_delta.plus)
    delta_minus = set(reference_delta.minus)
    h_delta_plus = letter_halo(e1, delta_plus, *RHO_E)
    n_delta_minus = deletion_neighborhood(e0, e1, delta_minus, *RHO_E)
    discovery_reference = delta_plus | h_delta_plus | n_delta_minus

    changed_queries = set(query_delta.plus)
    delta_queries = changed_queries | letter_halo(q1, changed_queries, *RHO_Q)
    all_q1 = set(range(len(q1)))
    subset_queries = all_q1 - delta_queries

    discovery = DiscoveryPlan(
        subset_query_indices=tuple(sorted(subset_queries)),
        subset_reference_indices=tuple(sorted(discovery_reference)),
        full_query_indices=tuple(sorted(delta_queries)),
        full_reference_indices=tuple(range(len(e1))),
        dbsize=dbsize,
    )

    manifest_fields: dict[str, int | bool | str] = {
        "delta_plus_count": len(delta_plus),
        "delta_minus_count": len(delta_minus),
        "modified_record_count": reference_delta.modified_record_count,
        "H_delta_plus_count": len(h_delta_plus),
        "N_delta_minus_count": len(n_delta_minus),
        "query_delta_plus_count": len(query_delta.plus),
        "query_delta_minus_count": len(query_delta.minus),
        "query_modified_record_count": query_delta.modified_record_count,
        "delta_query_count": len(delta_queries),
        "dbsize": dbsize,
        "rho_Q_before": RHO_Q[0],
        "rho_Q_after": RHO_Q[1],
        "rho_E_before": RHO_E[0],
        "rho_E_after": RHO_E[1],
        "length_model_includes_separator": True,
        "old_rows_reused_as_published_body": False,
        "development_exact_is_not_O1": True,
        "O1": "open",
        "O6_global_dependency": "open",
        "O8": "open",
        "O9": "open",
    }

    return UpdatePlan(
        engine=engine,
        groups=groups,
        tau=tau,
        dbsize=dbsize,
        reference_delta=reference_delta,
        query_delta=query_delta,
        reference_halo_delta_plus=frozenset(h_delta_plus),
        reference_neighborhood_delta_minus=frozenset(n_delta_minus),
        changed_query_indices=frozenset(changed_queries),
        delta_query_indices=frozenset(delta_queries),
        discovery=discovery,
        manifest_fields=manifest_fields,
    )


def with_replay_groups(
    plan: UpdatePlan,
    q1: Sequence[object],
    e1: Sequence[object],
    candidate_targets_by_query: Mapping[str, Iterable[str]],
) -> UpdatePlan:
    """Attach one replay plan per query group.

    Each group replays ``G union H_Q(G)`` against ``U_G union H_E(U_G)`` and
    keeps only rows whose query is in ``G`` and subject is in ``U_G``.  The
    caller supplies ``U_q`` by query accession after discovery parsing.
    """

    reference_index = accession_index(e1)
    replays: list[ReplayPlan] = []
    for group_index, (start, stop) in enumerate(group_ranges(len(q1), plan.groups)):
        primary = set(range(start, stop))
        query_context = primary | letter_halo(q1, primary, *RHO_Q)
        candidates = candidate_reference_indices(
            q1,
            primary,
            candidate_targets_by_query,
            reference_index,
        )
        reference_context = candidates | letter_halo(e1, candidates, *RHO_E)
        replays.append(
            ReplayPlan(
                group_index=group_index,
                primary_query_indices=tuple(sorted(primary)),
                context_query_indices=tuple(sorted(query_context)),
                candidate_reference_indices=tuple(sorted(candidates)),
                context_reference_indices=tuple(sorted(reference_context)),
                dbsize=plan.dbsize,
            )
        )

    return UpdatePlan(
        engine=plan.engine,
        groups=plan.groups,
        tau=plan.tau,
        dbsize=plan.dbsize,
        reference_delta=plan.reference_delta,
        query_delta=plan.query_delta,
        reference_halo_delta_plus=plan.reference_halo_delta_plus,
        reference_neighborhood_delta_minus=plan.reference_neighborhood_delta_minus,
        changed_query_indices=plan.changed_query_indices,
        delta_query_indices=plan.delta_query_indices,
        discovery=plan.discovery,
        replay_groups=tuple(replays),
        manifest_fields=plan.manifest_fields,
    )


def candidate_targets_from_outputs(
    plan: UpdatePlan,
    q1: Sequence[object],
    e1: Sequence[object],
    *,
    old_out: str | Path,
    subset_discovery_out: str | Path | None = None,
    full_deltaq_out: str | Path | None = None,
) -> dict[str, set[str]]:
    """Construct ``U_q`` without copying any old row bytes.

    For ``q in Q1 \\ DeltaQ``, this implements
    ``targets_q(Out(Q0,E0)) intersect ids(E1) union targets_q(subset)``.
    For ``q in DeltaQ``, this uses only full discovery against ``E1``.
    """

    e1_ids = set(accession_index(e1))
    q1_accessions = [record_accession(record) for record in q1]
    subset_queries = set(plan.discovery.subset_query_indices)
    full_queries = set(plan.discovery.full_query_indices)

    old_targets = parse_m8_targets(old_out)
    subset_targets = parse_m8_targets(subset_discovery_out) if subset_discovery_out else {}
    full_targets = parse_m8_targets(full_deltaq_out) if full_deltaq_out else {}

    candidates: dict[str, set[str]] = {}
    for index, query_id in enumerate(q1_accessions):
        if index in full_queries:
            candidates[query_id] = set(full_targets.get(query_id, set())) & e1_ids
            continue
        if index in subset_queries:
            from_old = set(old_targets.get(query_id, set())) & e1_ids
            from_subset = set(subset_targets.get(query_id, set())) & e1_ids
            candidates[query_id] = from_old | from_subset
            continue
        candidates[query_id] = set()
    return candidates


def identity_delta(old: Sequence[object], new: Sequence[object]) -> IdentityDelta:
    """Return identity deltas using ``(accession, SHA-256(sequence))``."""

    old_identities = {record_identity(record) for record in old}
    new_identities = {record_identity(record) for record in new}
    old_by_accession = {record_accession(record): record_identity(record) for record in old}
    new_by_accession = {record_accession(record): record_identity(record) for record in new}

    minus = frozenset(
        index
        for index, record in enumerate(old)
        if record_identity(record) not in new_identities
    )
    plus = frozenset(
        index
        for index, record in enumerate(new)
        if record_identity(record) not in old_identities
    )
    modified_accessions = {
        accession
        for accession, old_identity in old_by_accession.items()
        if accession in new_by_accession and new_by_accession[accession] != old_identity
    }
    modified_minus = frozenset(
        index
        for index, record in enumerate(old)
        if record_accession(record) in modified_accessions
    )
    modified_plus = frozenset(
        index
        for index, record in enumerate(new)
        if record_accession(record) in modified_accessions
    )
    return IdentityDelta(
        minus=minus,
        plus=plus,
        modified_plus=modified_plus,
        modified_minus=modified_minus,
    )


def deletion_neighborhood(
    old: Sequence[object],
    new: Sequence[object],
    deleted_old_indices: Iterable[int],
    before: int,
    after: int,
) -> set[int]:
    """Map deletion sites into ``E1`` and take record-count neighborhoods."""

    new_identity_positions = {
        record_identity(record): index for index, record in enumerate(new)
    }
    retained_old_to_new: dict[int, int] = {
        old_index: new_identity_positions[record_identity(record)]
        for old_index, record in enumerate(old)
        if record_identity(record) in new_identity_positions
    }

    neighborhood: set[int] = set()
    for deleted in deleted_old_indices:
        preceding_new_index: int | None = None
        for old_index in range(deleted - 1, -1, -1):
            if old_index in retained_old_to_new:
                preceding_new_index = retained_old_to_new[old_index]
                break

        mapped = 0 if preceding_new_index is None else preceding_new_index + 1
        start = max(0, mapped - before + 1)
        stop = min(len(new), mapped + after + 1)
        neighborhood.update(range(start, stop))
    return neighborhood


def read_fasta(path: str | Path) -> list[object]:
    """Read FASTA records, delegating to ``cutinv.records`` when available."""

    try:
        from . import records as records_module  # type: ignore
    except ImportError:
        records_module = None

    if records_module is not None:
        reader = getattr(records_module, "read_fasta", None)
        if reader is not None:
            return list(reader(path))

    records: list[Record] = []
    accession: str | None = None
    chunks: list[bytes] = []
    with Path(path).open("rb") as handle:
        for raw_line in handle:
            line = raw_line.rstrip(b"\r\n")
            if line.startswith(b">"):
                if accession is not None:
                    records.append(Record(accession=accession, sequence=b"".join(chunks)))
                header = line[1:].strip()
                accession = header.split(None, 1)[0].decode("utf-8")
                chunks = []
            elif accession is not None:
                chunks.append(line)
            elif line.strip():
                raise ValueError(f"sequence data before first FASTA header in {path}")
    if accession is not None:
        records.append(Record(accession=accession, sequence=b"".join(chunks)))
    return records


def record_identity(record: object) -> tuple[str, str]:
    """Return ``(accession, sha256(sequence_without_newlines))``."""

    try:
        from . import records as records_module  # type: ignore
    except ImportError:
        records_module = None

    if records_module is not None:
        identity = getattr(records_module, "record_identity", None)
        if identity is not None:
            return identity(record)
    sequence = record_sequence(record)
    return (record_accession(record), sha256(sequence).hexdigest())


def record_accession(record: object) -> str:
    accession = getattr(record, "accession", None)
    if accession is not None:
        return str(accession)
    identifier = getattr(record, "id", None)
    if identifier is not None:
        return str(identifier)
    name = getattr(record, "name", None)
    if name is not None:
        return str(name)
    header = getattr(record, "header", None)
    if header is not None:
        return str(header).split(None, 1)[0]
    if isinstance(record, tuple) and record:
        return str(record[0])
    raise TypeError(f"record has no accession-like field: {record!r}")


def record_sequence(record: object) -> bytes:
    sequence = getattr(record, "sequence", None)
    if sequence is None:
        sequence = getattr(record, "seq", None)
    if sequence is None and isinstance(record, tuple) and len(record) > 1:
        sequence = record[1]
    if sequence is None:
        raise TypeError(f"record has no sequence-like field: {record!r}")
    if isinstance(sequence, bytes):
        return sequence.replace(b"\n", b"").replace(b"\r", b"")
    return str(sequence).encode("utf-8").replace(b"\n", b"").replace(b"\r", b"")


def total_letters(records: Sequence[object]) -> int:
    """Return the release letter count used for ``--dbsize L``."""

    return sum(len(record_sequence(record)) for record in records)


def letter_lengths(records: Sequence[object]) -> list[int]:
    """Whole-record walk lengths: sequence length plus one separator byte."""

    return [len(record_sequence(record)) + 1 for record in records]


def letter_halo(
    records: Sequence[object],
    seeds: Iterable[int],
    before: int,
    after: int,
) -> set[int]:
    """Return record indices in the letter halo, excluding the seed set."""

    seed_set = {seed for seed in seeds if 0 <= seed < len(records)}
    if not seed_set:
        return set()

    try:
        from . import halo as halo_module  # type: ignore
    except ImportError:
        halo_module = None

    if halo_module is not None:
        external = getattr(halo_module, "letter_halo", None)
        if external is not None:
            return set(external(records, seed_set, before, after))

    lengths = letter_lengths(records)
    starts: list[int] = []
    cursor = 0
    for length in lengths:
        starts.append(cursor)
        cursor += length
    ends = [start + length for start, length in zip(starts, lengths)]

    halo: set[int] = set()
    for seed in seed_set:
        window_start = starts[seed] - before
        window_stop = ends[seed] + after
        for index, (start, stop) in enumerate(zip(starts, ends)):
            if index in seed_set:
                continue
            if start < window_stop and stop > window_start:
                halo.add(index)
    return halo


def group_ranges(n_query: int, groups: int) -> list[tuple[int, int]]:
    """Contiguous query cover; earlier groups receive the remainder."""

    try:
        from . import plan as plan_module  # type: ignore
    except ImportError:
        plan_module = None

    if plan_module is not None:
        external = getattr(plan_module, "group_ranges", None)
        if external is not None:
            return list(external(n_query, groups))

    if groups <= 0:
        raise ValueError("groups must be positive")
    quotient, remainder = divmod(n_query, groups)
    ranges: list[tuple[int, int]] = []
    start = 0
    for group_index in range(groups):
        width = quotient + (1 if group_index < remainder else 0)
        stop = start + width
        ranges.append((start, stop))
        start = stop
    return ranges


def accession_index(records: Sequence[object]) -> dict[str, int]:
    return {record_accession(record): index for index, record in enumerate(records)}


def candidate_reference_indices(
    q1: Sequence[object],
    primary_query_indices: Iterable[int],
    candidate_targets_by_query: Mapping[str, Iterable[str]],
    reference_index: Mapping[str, int],
) -> set[int]:
    candidates: set[int] = set()
    for query_index in primary_query_indices:
        query_id = record_accession(q1[query_index])
        for subject_id in candidate_targets_by_query.get(query_id, ()):
            if subject_id in reference_index:
                candidates.add(reference_index[subject_id])
    return candidates


def parse_m8_targets(path: str | Path | None) -> dict[str, set[str]]:
    """Parse qseqid/sseqid target sets from an m8 body.

    This parser deliberately returns identifiers only.  It does not preserve or
    expose row bytes, preventing old output from becoming a published body.
    """

    if path is None:
        return {}
    targets: MutableMapping[str, set[str]] = {}
    with Path(path).open("rb") as handle:
        for raw_line in handle:
            line = raw_line.rstrip(b"\r\n")
            if not line:
                continue
            fields = line.split(b"\t")
            if len(fields) < 2:
                raise ValueError(f"m8 row has fewer than two columns in {path}")
            query = fields[0].decode("utf-8")
            subject = fields[1].decode("utf-8")
            targets.setdefault(query, set()).add(subject)
    return dict(targets)

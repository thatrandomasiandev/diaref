"""Read-only verifier for existing Cut-Invariant run directories."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from .blast import BlastRefusal, validate_blast_alias, validate_blast_argv
from .contract import ContractRefusal, DiamondLogMismatch, check_diamond_log, validate_diamond_argv


@dataclass(frozen=True, slots=True)
class CheckReport:
    """Result written to ``RUN_DIR/check.json``."""

    status: str
    reasons: list[str]

    def as_dict(self) -> dict[str, object]:
        return {"status": self.status, "reasons": self.reasons}


def check_run(run_dir: str | Path) -> CheckReport:
    """Verify a completed or partial run without launching any search."""

    root = Path(run_dir)
    reasons: list[str] = []

    manifest = _read_json(root / "manifest.json", reasons)
    if isinstance(manifest, Mapping):
        _check_manifest(manifest, reasons)

    _check_required_files(root, reasons)
    command_docs = _load_commands(root, reasons)
    _check_commands(root, command_docs, reasons)
    _check_diamond_logs(root, command_docs, reasons)
    _check_blast_aliases(root, command_docs, reasons)
    _check_groups(root, command_docs, reasons)
    _check_published_rows(root, command_docs, reasons)
    _check_canonical_tabular(root, reasons)

    report = CheckReport("pass" if not reasons else "refused", reasons)
    (root / "check.json").write_text(
        json.dumps(report.as_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return report


def _check_manifest(manifest: Mapping[str, Any], reasons: list[str]) -> None:
    if manifest.get("tau") != 0:
        reasons.append("refusal.nonzero_tripwire_tau")

    obligations = {
        "O1": "open",
        "O6_global_dependency": "open",
        "O8": "open",
        "O9": "open",
    }
    for key, expected in obligations.items():
        if manifest.get(key) != expected:
            reasons.append(f"verification.manifest_{key}_not_open")

    if manifest.get("development_exact_is_not_O1") is not True:
        reasons.append("verification.development_exact_is_not_O1_missing")

    manifest_text = json.dumps(manifest, sort_keys=True).lower()
    if "speed" in manifest_text or "faster" in manifest_text:
        reasons.append("verification.speed_claim_present")


def _check_required_files(root: Path, reasons: list[str]) -> None:
    required = [
        "manifest.json",
        "discovery/subjects.json",
        "replay/groups.json",
        "published.m8",
    ]
    for relative in required:
        if not (root / relative).exists():
            reasons.append(f"verification.missing_file:{relative}")
    if not any((root / "commands").glob("discovery-*.json")):
        reasons.append("verification.missing_discovery_commands")
    if not any((root / "commands").glob("replay-*.json")):
        reasons.append("verification.missing_replay_commands")
    if not any((root / "logs").glob("discovery-*.stderr.txt")):
        reasons.append("verification.missing_discovery_logs")
    if not any((root / "logs").glob("replay-*.stderr.txt")):
        reasons.append("verification.missing_replay_logs")


def _load_commands(root: Path, reasons: list[str]) -> list[dict[str, Any]]:
    commands: list[dict[str, Any]] = []
    command_dir = root / "commands"
    for path in sorted(command_dir.glob("*.json")):
        doc = _read_json(path, reasons)
        if isinstance(doc, dict):
            doc["_path"] = path
            commands.append(doc)
        else:
            reasons.append(f"verification.invalid_command_json:{path.name}")
    return commands


def _check_commands(root: Path, commands: Iterable[Mapping[str, Any]], reasons: list[str]) -> None:
    for doc in commands:
        argv = doc.get("argv")
        engine = doc.get("engine")
        L = doc.get("L")
        n = doc.get("n")
        if not isinstance(argv, list) or not all(isinstance(item, str) for item in argv):
            reasons.append(f"verification.command_argv_invalid:{_command_name(doc)}")
            continue
        if not isinstance(L, int):
            reasons.append(f"refusal.missing_pin:{_command_name(doc)}")
            continue

        try:
            if engine == "diamond":
                validate_diamond_argv(argv, L)
            elif engine == "blast":
                if not isinstance(n, int):
                    reasons.append(f"refusal.missing_pin:{_command_name(doc)}")
                    continue
                validate_blast_argv(argv, L, n)
            else:
                reasons.append(f"refusal.command_outside_qualified_set:{_command_name(doc)}")
        except (ContractRefusal, BlastRefusal) as exc:
            reasons.append(str(exc))

        out = doc.get("out")
        if isinstance(out, str) and not (root / out).exists():
            reasons.append(f"verification.command_output_missing:{out}")


def _check_diamond_logs(root: Path, commands: Iterable[Mapping[str, Any]], reasons: list[str]) -> None:
    for doc in commands:
        if doc.get("engine") != "diamond":
            continue
        log = doc.get("stderr_log")
        if not isinstance(log, str):
            reasons.append(f"verification.log_missing:{_command_name(doc)}")
            continue
        path = root / log
        if not path.exists():
            reasons.append(f"verification.log_missing:{log}")
            continue
        try:
            check_diamond_log(path.read_text(encoding="utf-8"))
        except DiamondLogMismatch as exc:
            reasons.append(str(exc))


def _check_blast_aliases(root: Path, commands: Iterable[Mapping[str, Any]], reasons: list[str]) -> None:
    for doc in commands:
        if doc.get("engine") != "blast":
            continue
        alias = doc.get("alias")
        n = doc.get("n")
        min_seq_length = doc.get("min_seq_length")
        if not isinstance(alias, str) or not isinstance(n, int) or not isinstance(min_seq_length, int):
            reasons.append(f"refusal.missing_pin:{_command_name(doc)}")
            continue
        path = root / alias
        if not path.exists():
            reasons.append(f"verification.alias_missing:{alias}")
            continue
        try:
            validate_blast_alias(path.read_text(encoding="utf-8"), n, min_seq_length)
        except BlastRefusal as exc:
            reasons.append(str(exc))


def _check_groups(root: Path, commands: list[Mapping[str, Any]], reasons: list[str]) -> None:
    manifest = _read_json(root / "replay" / "groups.json", reasons)
    groups = manifest.get("groups") if isinstance(manifest, Mapping) else None
    if not isinstance(groups, list):
        reasons.append("verification.groups_json_invalid")
        return

    expected = 0
    for group in groups:
        if not isinstance(group, Mapping) or group.get("group_index") != expected:
            reasons.append("verification.group_order_invalid")
            return
        expected += 1

    replay_commands = sorted(
        (doc for doc in commands if doc.get("kind") == "replay"),
        key=lambda doc: int(doc.get("group_index", -1)),
    )
    cursor = 0
    for doc in replay_commands:
        group_range = doc.get("range")
        if (
            not isinstance(group_range, list)
            or len(group_range) != 2
            or not all(isinstance(value, int) for value in group_range)
            or group_range[0] != cursor
            or group_range[1] < group_range[0]
        ):
            reasons.append("verification.group_ranges_not_contiguous")
            return
        cursor = group_range[1]


def _check_published_rows(root: Path, commands: Iterable[Mapping[str, Any]], reasons: list[str]) -> None:
    published_path = root / "published.m8"
    if not published_path.exists():
        return

    expected = bytearray()
    for doc in sorted(
        (command for command in commands if command.get("kind") == "replay"),
        key=lambda command: int(command.get("group_index", -1)),
    ):
        query_ids = _string_set(doc.get("query_ids"))
        subject_ids = _string_set(doc.get("subject_ids"))
        query_order = _string_list(doc.get("query_order"))
        out = doc.get("out")
        if not query_order:
            reasons.append(f"refusal.missing_query_order:{_command_name(doc)}")
            continue
        if not isinstance(out, str) or not (root / out).exists():
            continue
        buckets = {query: [] for query in query_order}
        for row in _read_rows(root / out):
            fields = row.rstrip(b"\r\n").split(b"\t")
            if len(fields) < 2:
                reasons.append(f"verification.replay_row_malformed:{out}")
                continue
            query = fields[0].decode("utf-8")
            subject = fields[1].decode("utf-8")
            if query in query_ids and subject in subject_ids:
                buckets.setdefault(query, []).append(row.rstrip(b"\r\n") + b"\n")
            elif query in query_ids or subject in subject_ids:
                pass
        for query in query_order:
            for row in buckets.get(query, ()):
                expected.extend(row)

    actual = published_path.read_bytes()
    if actual != bytes(expected):
        reasons.append("verification.published_rows_not_kept_group_order")


def _check_canonical_tabular(root: Path, reasons: list[str]) -> None:
    for path in [root / "published.m8", *sorted((root / "discovery").glob("*.m8")), *sorted((root / "replay").glob("*.m8"))]:
        if not path.exists():
            continue
        data = path.read_bytes()
        if data and not data.endswith(b"\n"):
            reasons.append(f"verification.tabular_not_newline_terminated:{path.relative_to(root)}")
        for line in data.splitlines():
            if line and len(line.split(b"\t")) < 2:
                reasons.append(f"verification.tabular_row_malformed:{path.relative_to(root)}")
                break


def _read_json(path: Path, reasons: list[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        reasons.append(f"verification.missing_file:{path.name if path.parent.name == '.' else path.as_posix()}")
    except json.JSONDecodeError as exc:
        reasons.append(f"verification.invalid_json:{path.name}:{exc.msg}")
    return None


def _read_rows(path: Path) -> list[bytes]:
    with path.open("rb") as handle:
        return [line for line in handle if line.strip()]


def _string_set(value: object) -> set[str]:
    if not isinstance(value, list):
        return set()
    return {str(item) for item in value}


def _string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item) for item in value]


def _command_name(doc: Mapping[str, Any]) -> str:
    path = doc.get("_path")
    if isinstance(path, Path):
        return path.name
    kind = doc.get("kind", "command")
    group = doc.get("group_index", doc.get("shard_index", "unknown"))
    return f"{kind}-{group}"

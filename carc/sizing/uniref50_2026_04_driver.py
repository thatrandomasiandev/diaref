#!/usr/bin/env python3
"""Exploratory UniRef50 2026_04 sizing array driver.

This driver is intentionally split by Slurm array index.  It does not download
UniRef, does not read the 2026_03 archive, and does not submit jobs.
"""
from __future__ import annotations

import gzip
import hashlib
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from halo.contract import THETA_NR  # noqa: E402

LABEL = "exploratory"
SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
CURRENT_FASTA = Path(
    "/scratch1/jjt_373/halo-carc/exploratory/uniref50-pair-14379136/uniref50_current.fasta.gz"
)
CURRENT_BYTES = 9_182_717_121
CURRENT_MD5 = "0dd988dc772143255691f30c0fb9e396"
CURRENT_CLUSTERS = 41_243_524
CURRENT_RELEASE = "UniRef50 2026_04"
DIAMOND = Path("/scratch1/jjt_373/halo-carc/build/diamond-14307442/diamond/build/diamond")
DIAMOND_SHA256 = "598df3d14a666ea947c57cb41f4bd255ae65e69aaef710d8d2c1ca2d58e67b8e"
W1 = Path("/scratch1/jjt_373/halo-carc/transfer_20261116/files/pilots/pilot4b_two_axis/work/q1000.faa")
W1_MD5 = "73885735a402007a416ddcc7ef8b694a"
PREFIX_RECORDS_DEFAULT = 1_000_000
PREFIX_LETTERS = (1_000_000_000, 2_000_000_000, 4_000_000_000, 8_000_000_000, 16_000_000_000)
B_VALUES = (1, 2, 4, 8, 16)
RSS_CUT_BYTES = 230_400_000_000
WRAP = 60


@dataclass(frozen=True)
class Record:
    ident: str
    header: str
    length: int


def is_shared(path: Path | str) -> bool:
    got = os.path.realpath(path)
    shared = os.path.realpath(SHARED_CHECKOUT) if os.path.isdir(SHARED_CHECKOUT) else SHARED_CHECKOUT
    return got == shared or got == SHARED_CHECKOUT or got.startswith(shared.rstrip("/") + "/")


def refuse_shared(path: Path | str) -> None:
    if is_shared(path):
        print("refusing the shared checkout", file=sys.stderr)
        raise SystemExit(2)


def file_digest(path: Path, algorithm: str) -> str:
    digest = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require_current() -> None:
    if not CURRENT_FASTA.is_file():
        print(f"current FASTA missing: {CURRENT_FASTA}", file=sys.stderr)
        raise SystemExit(2)
    size = CURRENT_FASTA.stat().st_size
    if size != CURRENT_BYTES:
        print(f"current FASTA bytes {size} != {CURRENT_BYTES}", file=sys.stderr)
        raise SystemExit(2)
    md5 = file_digest(CURRENT_FASTA, "md5")
    if md5 != CURRENT_MD5:
        print(f"current FASTA md5 {md5} != {CURRENT_MD5}", file=sys.stderr)
        raise SystemExit(2)


def iter_fasta(path: Path):
    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        header: str | None = None
        parts: list[str] = []
        for line in handle:
            if line.startswith(">"):
                if header is not None:
                    seq = "".join(parts).replace("\n", "")
                    yield header.split()[0] if header.split() else "", header, seq
                header = line[1:].rstrip("\n")
                parts = []
            else:
                parts.append(line.rstrip("\n"))
        if header is not None:
            seq = "".join(parts).replace("\n", "")
            yield header.split()[0] if header.split() else "", header, seq


def iter_lengths(path: Path, limit_records: int | None = None) -> list[Record]:
    records: list[Record] = []
    for ident, header, seq in iter_fasta(path):
        records.append(Record(ident=ident, header=header, length=len(seq)))
        if limit_records is not None and len(records) >= limit_records:
            break
    return records


def write_lines(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".partial")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def common_header(task: str) -> list[str]:
    return [
        f"label: {LABEL}",
        f"task: {task}",
        "registered: false",
        "s3: false",
        "speed_claim: false",
        "O1: open",
        "O8: open",
        "O6_global_dependency: open",
        f"host: {socket.gethostname()}",
        f"current_fasta: {CURRENT_FASTA}",
        f"current_release: {CURRENT_RELEASE}",
        f"current_gz_bytes: {CURRENT_BYTES}",
        f"current_md5: {CURRENT_MD5}",
        f"current_clusters_release_note: {CURRENT_CLUSTERS}",
        "cluster_count_is_not_n: true",
        "cluster_count_is_not_L: true",
        "reads_2026_03: false",
        "downloads_uniref: false",
    ]


def task_count(out: Path) -> int:
    require_current()
    n = 0
    letters = 0
    for _ident, _header, seq in iter_fasta(CURRENT_FASTA):
        n += 1
        letters += len(seq)
        if n % 5_000_000 == 0:
            print(f"counted {n} records", file=sys.stderr, flush=True)
    write_lines(out / "A_count.tsv", [
        "key\tvalue",
        f"n\t{n}",
        f"L\t{letters}",
    ])
    write_lines(out / "A_count.txt", [
        *common_header("A_count_n_L"),
        "identity_required: false",
        "n_definition: FASTA record count",
        "L_definition: sum of sequence letters with separators excluded",
        f"n: {n}",
        f"L: {letters}",
    ])
    return 0


def side_sum(lengths: list[int], index: int, before: int, after: int) -> tuple[int, int, int, int]:
    before_letters = 0
    before_records = 0
    j = index - 1
    while before_letters < before and j >= 0:
        before_letters += lengths[j] + 1
        before_records += 1
        j -= 1
    after_letters = 0
    after_records = 0
    j = index + 1
    while after_letters < after and j < len(lengths):
        after_letters += lengths[j] + 1
        after_records += 1
        j += 1
    return before_records, after_records, before_letters, after_letters


def prefix_records() -> int:
    raw = os.environ.get("HALO_SIZING_PREFIX_RECORDS", str(PREFIX_RECORDS_DEFAULT))
    value = int(raw)
    if value <= 0:
        raise ValueError("HALO_SIZING_PREFIX_RECORDS must be positive")
    return value


def load_all_lengths() -> list[int]:
    """Lengths of every 2026_04 record. Counts only; sequences are discarded."""
    lengths: list[int] = []
    for _ident, _header, seq in iter_fasta(CURRENT_FASTA):
        lengths.append(len(seq))
        if len(lengths) % 5_000_000 == 0:
            print(f"lengths {len(lengths)}", file=sys.stderr, flush=True)
    return lengths


def window_cover(pref: list[int], i: int, n: int, before: int, after: int) -> tuple[int, int, int, int]:
    """Neighbor cover using the same length+delimiter step as side_sum."""
    import bisect
    j = bisect.bisect_right(pref, pref[i] - before) - 1
    if j < 0:
        j = 0
    bl = pref[i] - pref[j]
    br = i - j
    k = bisect.bisect_left(pref, pref[i + 1] + after)
    if k > n:
        k = n
    al = pref[k] - pref[i + 1]
    ar = k - (i + 1)
    return br, ar, bl, al


def task_full_census(out: Path) -> int:
    """Gap census and halo-cost ratio on every 2026_04 record. No alignment."""
    require_current()
    lengths = load_all_lengths()
    n = len(lengths)
    pref = [0]
    for length in lengths:
        pref.append(pref[-1] + length + 1)
    gap = {(16, 32): 0, (48, 36): 0}
    totals = {
        (16, 32): [0, 0],
        (48, 36): [0, 0],
    }
    for i in range(n):
        for radii in ((16, 32), (48, 36)):
            br, ar, bl, al = window_cover(pref, i, n, radii[0], radii[1])
            if bl < radii[0] or al < radii[1]:
                gap[radii] += 1
            totals[radii][0] += br + ar
            totals[radii][1] += bl + al
    rec_16, let_16 = totals[(16, 32)]
    rec_48, let_48 = totals[(48, 36)]
    write_lines(out / "B_gap_census.txt", [
        *common_header("B_gap_census_full"),
        "full_file_census: run",
        "counts_are_prefix_only: false",
        f"records_counted: {n}",
        f"letters_counted: {sum(lengths)}",
        "census_radii_1: before=16 after=32",
        # Reporting rename 2026-11-21: was gap_records_*; not G_E. See research/phase2/GAP_COUNTS.md.
        f"stream_short_of_radius_16_32: {gap[(16, 32)]}",
        "census_radii_2: before=48 after=36",
        "rho_E: before=48 after=36",
        f"stream_short_of_radius_48_36: {gap[(48, 36)]}",
        "alignment: none",
    ])
    write_lines(out / "C_halo_cost_ratio.txt", [
        *common_header("C_halo_cost_ratio_full"),
        "full_file_ratio: run",
        f"records_counted: {n}",
        "same_targets_for_both_halos: true",
        f"halo_16_32_total_records: {rec_16}",
        f"halo_48_36_total_records: {rec_48}",
        f"halo_records_per_target_16_32: {rec_16 / n if n else 'undefined'}",
        f"halo_records_per_target_48_36: {rec_48 / n if n else 'undefined'}",
        f"halo_record_ratio_48_36_over_16_32: {rec_48 / rec_16 if rec_16 else 'undefined'}",
        f"halo_16_32_total_letters: {let_16}",
        f"halo_48_36_total_letters: {let_48}",
        f"halo_letters_per_target_16_32: {let_16 / n if n else 'undefined'}",
        f"halo_letters_per_target_48_36: {let_48 / n if n else 'undefined'}",
        f"halo_letter_ratio_48_36_over_16_32: {let_48 / let_16 if let_16 else 'undefined'}",
        "letter_unit: sequence letters plus one delimiter per walked neighbor, same as side_sum",
        "alignment: none",
    ])
    return 0


def task_gap(out: Path) -> int:
    require_current()
    limit = prefix_records()
    records = iter_lengths(CURRENT_FASTA, limit_records=limit)
    lengths = [record.length for record in records]
    gap_16_32 = 0
    gap_48_36 = 0
    for i in range(len(lengths)):
        _br, _ar, bl, al = side_sum(lengths, i, 16, 32)
        if bl < 16 or al < 32:
            gap_16_32 += 1
        _br, _ar, bl, al = side_sum(lengths, i, 48, 36)
        if bl < 48 or al < 36:
            gap_48_36 += 1
    write_lines(out / "B_gap_census.txt", [
        *common_header("B_gap_census"),
        "full_file_census: not_run",
        "full_file_census_reason: carc/gap/census/driver.py has fixed inputs and does not accept an arbitrary FASTA and radii; this 8h-capped job declares a prefix instead",
        "existing_census_reused: halo semantics from engineering/fast_update.py, not the fixed-input sbatch",
        f"prefix_records_declared: {limit}",
        f"prefix_records_counted: {len(lengths)}",
        f"prefix_letters: {sum(lengths)}",
        "census_radii_1: before=16 after=32",
        # Reporting rename 2026-11-21: was gap_records_*; not G_E. See research/phase2/GAP_COUNTS.md.
        f"stream_short_of_radius_16_32: {gap_16_32}",
        "census_radii_2: before=48 after=36",
        "rho_E: before=48 after=36",
        f"stream_short_of_radius_48_36: {gap_48_36}",
        "counts_are_prefix_only: true",
    ])
    return 0


def task_ratio(out: Path) -> int:
    require_current()
    limit = prefix_records()
    records = iter_lengths(CURRENT_FASTA, limit_records=limit)
    lengths = [record.length for record in records]
    totals = {
        "16_32_records": 0,
        "16_32_letters": 0,
        "48_36_records": 0,
        "48_36_letters": 0,
    }
    for i in range(len(lengths)):
        br, ar, bl, al = side_sum(lengths, i, 16, 32)
        totals["16_32_records"] += br + ar
        totals["16_32_letters"] += bl + al
        br, ar, bl, al = side_sum(lengths, i, 48, 36)
        totals["48_36_records"] += br + ar
        totals["48_36_letters"] += bl + al
    n = len(lengths)
    ratio_records = "undefined" if totals["16_32_records"] == 0 else str(totals["48_36_records"] / totals["16_32_records"])
    ratio_letters = "undefined" if totals["16_32_letters"] == 0 else str(totals["48_36_letters"] / totals["16_32_letters"])
    write_lines(out / "C_halo_cost_ratio.txt", [
        *common_header("C_halo_cost_ratio"),
        "full_file_ratio: not_run",
        "full_file_ratio_reason: same prefix rule as task B under the 8h cap",
        f"prefix_records_declared: {limit}",
        f"prefix_records_counted: {n}",
        "same_targets_for_both_halos: true",
        f"halo_16_32_total_records: {totals['16_32_records']}",
        f"halo_48_36_total_records: {totals['48_36_records']}",
        f"halo_records_per_target_16_32: {totals['16_32_records'] / n if n else 'undefined'}",
        f"halo_records_per_target_48_36: {totals['48_36_records'] / n if n else 'undefined'}",
        f"halo_record_ratio_48_36_over_16_32: {ratio_records}",
        f"halo_16_32_total_letters: {totals['16_32_letters']}",
        f"halo_48_36_total_letters: {totals['48_36_letters']}",
        f"halo_letters_per_target_16_32: {totals['16_32_letters'] / n if n else 'undefined'}",
        f"halo_letters_per_target_48_36: {totals['48_36_letters'] / n if n else 'undefined'}",
        f"halo_letter_ratio_48_36_over_16_32: {ratio_letters}",
        "ratio_written_only_because_same_targets: true",
    ])
    return 0


def theta_nr_with_block(b_value: int) -> list[str]:
    flags = list(THETA_NR)
    index = flags.index("-b") + 1
    flags[index] = str(b_value)
    return flags


def write_prefix(src: Path, dest: Path, target_letters: int) -> tuple[int, bool]:
    written = 0
    truncated = False
    with dest.open("w", encoding="utf-8", newline="\n") as out:
        for _ident, header, seq in iter_fasta(src):
            if written >= target_letters:
                break
            need = target_letters - written
            piece = seq if len(seq) <= need else seq[:need]
            if len(piece) < len(seq):
                truncated = True
            out.write(">")
            out.write(header)
            out.write("\n")
            for start in range(0, len(piece), WRAP):
                out.write(piece[start:start + WRAP])
                out.write("\n")
            written += len(piece)
            if truncated:
                break
    return written, truncated


def read_maxrss_kb(path: Path) -> int | None:
    if not path.is_file():
        return None
    for line in path.read_text(errors="replace").splitlines():
        if "Maximum resident set size" in line:
            return int(line.rsplit(":", 1)[1].strip())
    return None


def run_timed(argv: list[str], time_path: Path, log_path: Path) -> tuple[int, float, int | None]:
    """Wall time and the child's VmHWM. Compute nodes have no /usr/bin/time."""
    start = time.monotonic()
    peak_kb = 0
    with log_path.open("w") as log:
        proc = subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=log)
        while True:
            status = Path(f"/proc/{proc.pid}/status")
            try:
                text = status.read_text(encoding="utf-8", errors="replace")
            except OSError:
                text = ""
            for line in text.splitlines():
                if line.startswith("VmHWM:"):
                    peak_kb = max(peak_kb, int(line.split()[1]))
                    break
            if proc.poll() is not None:
                break
            time.sleep(0.2)
    wall_s = time.monotonic() - start
    time_path.write_text(
        f"Maximum resident set size (kbytes): {peak_kb}\n",
        encoding="utf-8",
    )
    return proc.returncode, wall_s, peak_kb or None


def queue_wait_lines() -> list[str]:
    job = os.environ.get("SLURM_JOB_ID", "")
    if not job:
        return ["queue_wait_s: unavailable", "queue_wait_reason: SLURM_JOB_ID unset"]
    proc = subprocess.run(
        ["scontrol", "show", "job", job],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    body = proc.stdout if proc.returncode == 0 else proc.stderr
    match_submit = re.search(r"SubmitTime=([0-9T:\-]+)", body)
    match_start = re.search(r"StartTime=([0-9T:\-]+)", body)
    lines = [f"scontrol_show_job_exit: {proc.returncode}"]
    if match_submit and match_start:
        submit = match_submit.group(1)
        start = match_start.group(1)
        lines.append(f"submit_time: {submit}")
        lines.append(f"start_time: {start}")
        try:
            submit_dt = datetime.strptime(submit, "%Y-%m-%dT%H:%M:%S")
            start_dt = datetime.strptime(start, "%Y-%m-%dT%H:%M:%S")
            lines.append(f"queue_wait_s: {(start_dt - submit_dt).total_seconds():.0f}")
        except ValueError:
            lines.append("queue_wait_s: unavailable")
    else:
        lines.append("queue_wait_s: unavailable")
    return lines


def probe_query_path() -> Path:
    """Query FASTA for an L* probe. Override with HALO_PROBE_QUERY.

    L* is valid only when this is the largest S3 query group (most letters).
    The default W1 path is retained for older rungs and is query_underscaled
    for the S3 gate.
    """
    raw = os.environ.get("HALO_PROBE_QUERY", "")
    if raw:
        return Path(raw)
    return W1


def require_probe_inputs() -> list[str]:
    if not DIAMOND.is_file():
        print(f"diamond missing: {DIAMOND}", file=sys.stderr)
        raise SystemExit(2)
    diamond_sha = file_digest(DIAMOND, "sha256")
    if diamond_sha != DIAMOND_SHA256:
        print(f"diamond sha256 {diamond_sha} != {DIAMOND_SHA256}", file=sys.stderr)
        raise SystemExit(2)
    query = probe_query_path()
    if not query.is_file():
        print(f"probe query missing: {query}", file=sys.stderr)
        raise SystemExit(2)
    query_md5 = file_digest(query, "md5")
    if query == W1 and query_md5 != W1_MD5:
        print(f"W1 md5 {query_md5} != {W1_MD5}", file=sys.stderr)
        raise SystemExit(2)
    letters = 0
    with query.open("rt", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.startswith(">"):
                letters += len(line.strip())
    role = "largest_s3_query_group" if letters >= 69_693_739 else "query_underscaled"
    return [
        f"diamond_sha256: {diamond_sha}",
        f"query_path: {query}",
        f"query_md5: {query_md5}",
        f"query_letters: {letters}",
        f"query_role: {role}",
    ]


def summarize_lstar(out: Path) -> None:
    rows = []
    for target in PREFIX_LETTERS:
        path = out / f"D_L{target}" / "rung.txt"
        if not path.is_file():
            rows.append((target, False, None, "not_run"))
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        maxrss_match = re.search(r"maxrss_bytes: ([0-9]+)", text)
        complete = "rung_complete: true" in text
        if complete and maxrss_match:
            rows.append((target, True, int(maxrss_match.group(1)), "complete"))
        else:
            rows.append((target, False, None, "incomplete"))
    missing = [target for target, complete, _rss, status in rows if not complete and status == "not_run"]
    incomplete = [target for target, complete, _rss, status in rows if not complete and status == "incomplete"]
    lines = [
        *common_header("D_lstar_summary"),
        "L_star_definition: max {L' : MaxRSS(L') <= 0.9*256*10^9}",
        f"rss_cut_bytes: {RSS_CUT_BYTES}",
        "mem_request: 240G",
        "mem_request_note: a request below 230400000000 bytes cannot observe L_star; 240G may queue",
    ]
    for target, complete, rss, status in rows:
        lines.append(f"rung_status_{target}: {status}")
        if rss is not None:
            lines.append(f"rung_maxrss_bytes_{target}: {rss}")
    if missing or incomplete:
        lines.append("L_star_letters: unmeasured")
        lines.append(f"L_star_reason_missing_rungs: {','.join(str(x) for x in missing) if missing else 'none'}")
        lines.append(f"L_star_reason_incomplete_rungs: {','.join(str(x) for x in incomplete) if incomplete else 'none'}")
    else:
        qualifying = [target for target, _complete, rss, _status in rows if rss is not None and rss <= RSS_CUT_BYTES]
        lines.append(f"L_star_letters: {max(qualifying) if qualifying else 'none'}")
    write_lines(out / "D_LSTAR.txt", lines)


def task_probe(out: Path, d_index: int) -> int:
    require_current()
    input_lines = require_probe_inputs()
    target = PREFIX_LETTERS[d_index]
    b_value = B_VALUES[d_index]
    rung = out / f"D_L{target}"
    if rung.exists():
        print(f"refusing existing rung directory: {rung}", file=sys.stderr)
        return 2
    rung.mkdir(parents=True)
    prefix = rung / "prefix.faa"
    db = rung / "refdb"
    hits = rung / "hits.m8"
    written, truncated = write_prefix(CURRENT_FASTA, prefix, target)
    lines = [
        *common_header(f"D{d_index}_single_block_probe"),
        *input_lines,
        f"L_prime: {target}",
        f"b_value: {b_value}",
        "b_rule: -b >= L'/1e9",
        "theta: theta*_nr = theta_nr from halo.contract.THETA_NR with -b overwritten, plus --algo 0",
        "dbsize_added: false",
        "algo_0_added: true",
        "algo_0_reason: S3 gate L* must measure double-indexed RSS; query-indexed is not theta*_nr",
        f"mem_request: {os.environ.get('HALO_PROBE_MEM', '240G')}",
        "mem_request_note: first rung is 64G; later rungs are 1.3 times the previous MaxRSS scaled by L'",
        "time_request: 08:00:00",
        "time_request_note: descriptive cap, not a speed claim, not O1, not S3",
        f"prefix_letters_written: {written}",
        f"prefix_last_record_truncated: {str(truncated).lower()}",
        *queue_wait_lines(),
    ]
    if written != target:
        lines.extend([
            "rung_complete: false",
            "rung_reason: current FASTA ended before L'",
        ])
        write_lines(rung / "rung.txt", lines)
        summarize_lstar(out)
        return 0
    make_rc, make_wall, make_kb = run_timed(
        [str(DIAMOND), "makedb", "--in", str(prefix), "--db", str(db), "--threads", "2"],
        rung / "makedb.time",
        rung / "makedb.log",
    )
    blast_rc = 1
    blast_wall = 0.0
    blast_kb = None
    query = probe_query_path()
    argv = [
        str(DIAMOND),
        "blastp",
        "--db", str(db),
        "--query", str(query),
        "--out", str(hits),
        *theta_nr_with_block(b_value),
        "--algo", "0",
    ]
    if make_rc == 0:
        blast_rc, blast_wall, blast_kb = run_timed(argv, rung / "blastp.time", rung / "blastp.log")
    max_kb = max(value for value in (make_kb, blast_kb) if value is not None) if make_kb is not None or blast_kb is not None else None
    max_bytes = max_kb * 1024 if max_kb is not None else None
    lines.extend([
        "blastp_argv: " + " ".join(argv),
        f"makedb_exit: {make_rc}",
        f"makedb_wall_s: {make_wall:.6f}",
        f"makedb_maxrss_kbytes: {make_kb if make_kb is not None else 'unread'}",
        f"blastp_exit: {blast_rc}",
        f"blastp_wall_s: {blast_wall:.6f}",
        f"blastp_maxrss_kbytes: {blast_kb if blast_kb is not None else 'unread'}",
        f"maxrss_kbytes: {max_kb if max_kb is not None else 'unread'}",
        f"maxrss_bytes: {max_bytes if max_bytes is not None else 'unread'}",
        f"within_rss_cut: {str(max_bytes is not None and max_bytes <= RSS_CUT_BYTES).lower()}",
        f"rung_complete: {str(make_rc == 0 and blast_rc == 0 and max_bytes is not None).lower()}",
    ])
    write_lines(rung / "rung.txt", lines)
    for child in (prefix, hits):
        child.unlink(missing_ok=True)
    for pattern in ("refdb*",):
        for child in rung.glob(pattern):
            if child.is_dir():
                shutil.rmtree(child, ignore_errors=True)
            elif child.is_file():
                child.unlink(missing_ok=True)
    summarize_lstar(out)
    return 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "full":
        refuse_shared(ROOT)
        refuse_shared(Path(__file__).resolve())
        sizing = os.environ.get("HALO_SIZING", "")
        if not sizing:
            print("HALO_SIZING is unset", file=sys.stderr)
            return 2
        refuse_shared(sizing)
        out = Path(argv[0])
        out.mkdir(parents=True, exist_ok=True)
        return task_full_census(out)
    if len(argv) == 3 and argv[1] == "probe":
        refuse_shared(ROOT)
        refuse_shared(Path(__file__).resolve())
        sizing = os.environ.get("HALO_SIZING", "")
        if not sizing:
            print("HALO_SIZING is unset", file=sys.stderr)
            return 2
        refuse_shared(sizing)
        out = Path(argv[0])
        out.mkdir(parents=True, exist_ok=True)
        letters = int(argv[2])
        if letters not in PREFIX_LETTERS:
            print(f"probe letters not in the registered ladder: {letters}", file=sys.stderr)
            return 2
        return task_probe(out, PREFIX_LETTERS.index(letters))
    if len(argv) != 2:
        print("usage: uniref50_2026_04_driver.py OUT TASK_INDEX|full|probe LETTERS", file=sys.stderr)
        return 2
    refuse_shared(ROOT)
    refuse_shared(Path(__file__).resolve())
    sizing = os.environ.get("HALO_SIZING", "")
    if not sizing:
        print("HALO_SIZING is unset", file=sys.stderr)
        return 2
    refuse_shared(sizing)
    out = Path(argv[0])
    task = int(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    if task == 0:
        return task_count(out)
    if task == 1:
        return task_gap(out)
    if task == 2:
        return task_ratio(out)
    if 3 <= task <= 7:
        return task_probe(out, task - 3)
    print(f"unknown task index: {task}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

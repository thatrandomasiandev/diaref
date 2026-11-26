#!/usr/bin/env python3
"""Bounded-memory UniRef/Swiss-Prot pair analysis (exploratory sizing).

Replaces the in-memory S2–S5 path of xml_cluster_strip_2026_03.sbatch that OOM'd
at 16G (job 14471750). PAIR field semantics match fb738fd lines 188–207.

s3=false. speed_claim=false. label=exploratory. Not O1.

Frozen imports only: engineering/fast_update.py, nrec/nrec.py, xml_to_fasta helpers.
Never modifies those modules.
"""
from __future__ import annotations

import array
import gzip
import hashlib
import json
import os
import struct
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "engineering"), str(ROOT / "nrec")]
import fast_update as F  # noqa: E402
import nrec as maintained_nrec  # noqa: E402
from carc.sizing.xml_to_fasta import local, open_text  # noqa: E402

DIGEST = 32
LEN_FMT = "I"  # uint32; UniRef seq lengths fit


def _mark(msg: str) -> None:
    line = msg if msg.endswith("\n") else msg + "\n"
    sys.stdout.write(line)
    sys.stdout.flush()
    sys.stderr.write(line)
    sys.stderr.flush()


def _atomic_write_text(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".partial")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".partial")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def norm_header(h: str) -> str:
    """Match fb738fd sbatch: strip one leading 'Cluster: ', then \\\\ → \\."""
    x = h
    if x.startswith("Cluster: "):
        x = x[len("Cluster: ") :]
    return x.replace("\\\\", "\\")


def open_fasta_binary(path: Path):
    if str(path).endswith(".gz"):
        return gzip.open(path, "rb")
    return path.open("rb")


def iter_fasta_records(path: Path):
    """Stream (id, hdr, seq) with read_fasta_fast semantics (no whole-file str).

    Records are split on b'\\n>'. Leading '>' on the first chunk is stripped.
    id = hdr.split()[0]; seq = rest with '\\n' removed. '\\r' is not stripped.
    """
    with open_fasta_binary(path) as handle:
        buf = b""
        first = True
        while True:
            chunk = handle.read(1 << 20)
            if not chunk:
                break
            buf += chunk
            while True:
                idx = buf.find(b"\n>")
                if idx < 0:
                    break
                piece = buf[:idx]
                buf = buf[idx + 2 :]  # skip \n>
                if first:
                    first = False
                    if piece.startswith(b">"):
                        piece = piece[1:]
                if not piece:
                    continue
                text = piece.decode()
                head, _, rest = text.partition("\n")
                yield head.split()[0], head, rest.replace("\n", "")
        if buf:
            piece = buf
            if first:
                if piece.startswith(b">"):
                    piece = piece[1:]
            if piece:
                text = piece.decode()
                head, _, rest = text.partition("\n")
                yield head.split()[0], head, rest.replace("\n", "")


def records_equal_to_read_fasta_fast(path: Path, limit: int | None = None) -> bool:
    """P(f) == read_fasta_fast(f) on all records (or first `limit`)."""
    ref = F.read_fasta_fast(path)
    if limit is not None:
        ref = ref[:limit]
    got = []
    for i, rec in enumerate(iter_fasta_records(path)):
        if limit is not None and i >= limit:
            break
        got.append(rec)
    return got == ref


class DigestList:
    """list-like of 32-byte digests backed by a contiguous buffer (for frozen sigma)."""

    __slots__ = ("_buf", "_n")

    def __init__(self, buf: bytearray | bytes, n: int):
        self._buf = buf
        self._n = n

    def __len__(self) -> int:
        return self._n

    def __getitem__(self, i: int) -> bytes:
        if isinstance(i, slice):
            raise TypeError("DigestList slice not supported")
        if i < 0:
            i += self._n
        off = i * DIGEST
        return bytes(self._buf[off : off + DIGEST])


def _bisect_digest(sorted_digests: bytes, key: bytes) -> int:
    """Return index of key in sorted contiguous digests, or -1."""
    n = len(sorted_digests) // DIGEST
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        off = mid * DIGEST
        cur = sorted_digests[off : off + DIGEST]
        if cur < key:
            lo = mid + 1
        else:
            hi = mid
    if lo < n and sorted_digests[lo * DIGEST : (lo + 1) * DIGEST] == key:
        return lo
    return -1


def _sort_digest_index(
    digests: bytearray, n: int, work: Path, tag: str
) -> tuple[bytes, array.array]:
    """Return (sorted_digests_bytes, order_array) via external sort (bounded -S)."""
    raw = work / f"{tag}.digest_idx.tsv"
    sorted_path = work / f"{tag}.digest_idx.sorted"
    with raw.open("w", encoding="utf-8") as handle:
        for i in range(n):
            off = i * DIGEST
            handle.write(f"{digests[off:off+DIGEST].hex()}\t{i}\n")
    subprocess.run(
        ["sort", "-k", "1,1", "-S", "2G", "-T", str(work), "-o", str(sorted_path), str(raw)],
        check=True,
    )
    order = array.array("I")
    out = bytearray(n * DIGEST)
    with sorted_path.open(encoding="utf-8") as handle:
        for k, line in enumerate(handle):
            hx, idx_s = line.rstrip("\n").split("\t")
            order.append(int(idx_s))
            out[k * DIGEST : (k + 1) * DIGEST] = bytes.fromhex(hx)
    if len(order) != n:
        raise SystemExit(f"digest sort length {len(order)} != {n}")
    return bytes(out), order
class ReleaseIndex:
    """Compact per-release tables built by streaming."""

    __slots__ = ("n", "L", "digests", "lens", "md5", "acc_tsv", "path")

    def __init__(self, n, L, digests, lens, md5, acc_tsv, path):
        self.n = n
        self.L = L
        self.digests = digests
        self.lens = lens
        self.md5 = md5
        self.acc_tsv = acc_tsv
        self.path = path


def index_release(path: Path, work: Path, tag: str) -> ReleaseIndex:
    """Stream path → digests/lens in memory + accession TSV on disk; compute n, L, md5."""
    _mark(f"stage_index_{tag}_start")
    t0 = time.perf_counter()
    work.mkdir(parents=True, exist_ok=True)
    digests = bytearray()
    lens = array.array(LEN_FMT)
    acc_tsv = work / f"{tag}.acc.tsv"
    md5 = hashlib.md5()
    n = 0
    L = 0
    # md5 of file bytes (same as md5_file in sbatch)
    with path.open("rb") as raw:
        for chunk in iter(lambda: raw.read(1 << 20), b""):
            md5.update(chunk)
    with acc_tsv.open("w", encoding="utf-8") as acc_out:
        for acc, hdr, seq in iter_fasta_records(path):
            identity = hashlib.sha256((hdr + "\n" + seq).encode()).digest()
            seq_sha = hashlib.sha256(seq.encode()).digest()
            hdr_sha = hashlib.sha256(hdr.encode()).digest()
            norm_sha = hashlib.sha256(norm_header(hdr).encode()).digest()
            digests.extend(identity)
            if len(seq) > 0xFFFFFFFF:
                raise SystemExit(f"sequence longer than uint32 at {n}")
            lens.append(len(seq))
            L += len(seq)
            # columns: idx, acc, identity_hex, seq_sha_hex, hdr_sha_hex, norm_sha_hex
            acc_out.write(
                f"{n}\t{acc}\t{identity.hex()}\t{seq_sha.hex()}\t{hdr_sha.hex()}\t{norm_sha.hex()}\n"
            )
            n += 1
            if n % 2_000_000 == 0:
                _mark(f"stage_index_{tag}_progress n={n}")
    elapsed = time.perf_counter() - t0
    meta = {
        "n": n,
        "L": L,
        "md5": md5.hexdigest(),
        "wall_s": elapsed,
        "digest_bytes": len(digests),
        "path": str(path),
    }
    _atomic_write_text(work / f"stage_index_{tag}.json", json.dumps(meta, indent=2) + "\n")
    _mark(f"stage_index_{tag}_end n={n} L={L} md5={md5.hexdigest()} wall_s={elapsed:.3f}")
    return ReleaseIndex(n, L, digests, lens, md5.hexdigest(), acc_tsv, path)


def check_o7(idx: ReleaseIndex, tag: str, work: Path) -> None:
    """Refuse duplicate identities (F.hashes) or duplicate accessions — same as selection()."""
    _mark(f"stage_o7_{tag}_start")
    t0 = time.perf_counter()
    sorted_d, _order = _sort_digest_index(idx.digests, idx.n, work, f"o7_{tag}")
    for i in range(1, idx.n):
        a = sorted_d[(i - 1) * DIGEST : i * DIGEST]
        b = sorted_d[i * DIGEST : (i + 1) * DIGEST]
        if a == b:
            raise ValueError("duplicate identities (equal header+sequence hashes) are rejected (O7)")
    # accession uniqueness via sort
    sorted_acc = work / f"{tag}.acc.sorted"
    subprocess.run(
        ["sort", "-t", "\t", "-k", "2,2", "-S", "2G", "-T", str(work), "-o", str(sorted_acc), str(idx.acc_tsv)],
        check=True,
    )
    prev = None
    with sorted_acc.open(encoding="utf-8") as handle:
        for line in handle:
            acc = line.split("\t", 2)[1]
            if prev is not None and acc == prev:
                raise ValueError("duplicate identifiers are rejected (O7)")
            prev = acc
    elapsed = time.perf_counter() - t0
    _atomic_write_text(
        work / f"stage_o7_{tag}.json",
        json.dumps({"ok": True, "wall_s": elapsed}, indent=2) + "\n",
    )
    _mark(f"stage_o7_{tag}_end wall_s={elapsed:.3f}")


def compute_delta_nrec(
    old: ReleaseIndex, new: ReleaseIndex, before: int, after: int, work: Path
) -> tuple[set[int], set[int]]:
    """Δ and N_rec using frozen sigma; digests compact; membership via sorted digests."""
    _mark(f"stage_delta_nrec_start before={before} after={after}")
    t0 = time.perf_counter()
    sorted_old, order_old = _sort_digest_index(old.digests, old.n, work, "delta_old")
    oh = DigestList(old.digests, old.n)
    nh = DigestList(new.digests, new.n)
    olens = old.lens  # array('I') — indexed like list[int]
    nlens = new.lens
    delta: set[int] = set()
    n_rec: set[int] = set()
    for i in range(new.n):
        h = nh[i]
        pos = _bisect_digest(sorted_old, h)
        if pos < 0:
            delta.add(i)
            continue
        j = int(order_old[pos])
        if maintained_nrec.sigma(oh, olens, j, before, after) != maintained_nrec.sigma(
            nh, nlens, i, before, after
        ):
            n_rec.add(i)
    elapsed = time.perf_counter() - t0
    d_sha = hashlib.sha256()
    for i in sorted(delta):
        d_sha.update(struct.pack("<I", i))
    n_sha = hashlib.sha256()
    for i in sorted(n_rec):
        n_sha.update(struct.pack("<I", i))
    payload = {
        "delta_n": len(delta),
        "n_rec_n": len(n_rec),
        "delta_sha256": d_sha.hexdigest(),
        "n_rec_sha256": n_sha.hexdigest(),
        "wall_s": elapsed,
        "before": before,
        "after": after,
    }
    _atomic_write_text(work / "stage_delta_nrec.json", json.dumps(payload, indent=2) + "\n")
    _atomic_write_text(
        work / "delta_indices.txt",
        "".join(f"{i}\n" for i in sorted(delta)),
    )
    _atomic_write_text(
        work / "n_rec_indices.txt",
        "".join(f"{i}\n" for i in sorted(n_rec)),
    )
    _mark(
        f"stage_delta_nrec_end delta={len(delta)} n_rec={len(n_rec)} "
        f"delta_sha256={d_sha.hexdigest()} n_rec_sha256={n_sha.hexdigest()} wall_s={elapsed:.3f}"
    )
    return delta, n_rec

def accession_churn(old: ReleaseIndex, new: ReleaseIndex, work: Path) -> dict:
    """AC_added / AC_removed / AC_sequence_changed via sort + merge on accession."""
    _mark("stage_ac_start")
    t0 = time.perf_counter()
    old_s = work / "old.acc.by_acc"
    new_s = work / "new.acc.by_acc"
    subprocess.run(
        ["sort", "-t", "\t", "-k", "2,2", "-S", "2G", "-T", str(work), "-o", str(old_s), str(old.acc_tsv)],
        check=True,
    )
    subprocess.run(
        ["sort", "-t", "\t", "-k", "2,2", "-S", "2G", "-T", str(work), "-o", str(new_s), str(new.acc_tsv)],
        check=True,
    )
    added = removed = seq_changed = 0

    def parse(line: str):
        parts = line.rstrip("\n").split("\t")
        # idx, acc, identity, seq_sha, hdr_sha, norm_sha
        return parts[1], parts[3]

    with old_s.open(encoding="utf-8") as fo, new_s.open(encoding="utf-8") as fn:
        lo = fo.readline()
        ln = fn.readline()
        while lo or ln:
            if not ln:
                removed += 1
                lo = fo.readline()
                continue
            if not lo:
                added += 1
                ln = fn.readline()
                continue
            ao, so = parse(lo)
            an, sn = parse(ln)
            if ao < an:
                removed += 1
                lo = fo.readline()
            elif ao > an:
                added += 1
                ln = fn.readline()
            else:
                if so != sn:
                    seq_changed += 1
                lo = fo.readline()
                ln = fn.readline()
    elapsed = time.perf_counter() - t0
    out = {
        "AC_added": added,
        "AC_removed": removed,
        "AC_sequence_changed": seq_changed,
        "wall_s": elapsed,
    }
    _atomic_write_text(work / "stage_ac.json", json.dumps(out, indent=2) + "\n")
    _mark(
        f"stage_ac_end AC_added={added} AC_removed={removed} "
        f"AC_sequence_changed={seq_changed} wall_s={elapsed:.3f}"
    )
    return out


def classify_w(
    old: ReleaseIndex,
    new: ReleaseIndex,
    delta: set[int],
    n_rec: set[int],
    work: Path,
) -> dict:
    """W classification with original rule order; Δ rows join old by accession via sort-merge."""
    _mark("stage_w_start")
    t0 = time.perf_counter()
    W = delta | n_rec
    window_only = sum(1 for i in n_rec if i not in delta)
    # Emit Δ rows (non-window W) as TSV for join: acc, seq_sha, hdr_sha, norm_sha, idx
    delta_tsv = work / "w_delta_rows.tsv"
    # Load new acc rows only for indices in delta (stream new.acc.tsv once)
    need = delta  # window_only already counted; classify only Δ
    with new.acc_tsv.open(encoding="utf-8") as hin, delta_tsv.open("w", encoding="utf-8") as hout:
        for line in hin:
            idx_s, acc, _ident, seq_sha, hdr_sha, norm_sha = line.rstrip("\n").split("\t")
            idx = int(idx_s)
            if idx in need:
                # sort key = acc
                hout.write(f"{acc}\t{seq_sha}\t{hdr_sha}\t{norm_sha}\t{idx}\n")
    delta_sorted = work / "w_delta_rows.by_acc"
    subprocess.run(
        ["sort", "-t", "\t", "-k", "1,1", "-S", "2G", "-T", str(work), "-o", str(delta_sorted), str(delta_tsv)],
        check=True,
    )
    old_s = work / "old.acc.by_acc"
    if not old_s.exists():
        subprocess.run(
            ["sort", "-t", "\t", "-k", "2,2", "-S", "2G", "-T", str(work), "-o", str(old_s), str(old.acc_tsv)],
            check=True,
        )
    added_w = seq_changed = header_only = header_only_format_only = 0

    def parse_old(line: str):
        parts = line.rstrip("\n").split("\t")
        return parts[1], parts[3], parts[4], parts[5]  # acc, seq, hdr, norm

    def parse_delta(line: str):
        parts = line.rstrip("\n").split("\t")
        return parts[0], parts[1], parts[2], parts[3], int(parts[4])

    with old_s.open(encoding="utf-8") as fo, delta_sorted.open(encoding="utf-8") as fd:
        lo = fo.readline()
        ld = fd.readline()
        while ld:
            ad, sd, hd, nd, idx = parse_delta(ld)
            # advance old until acc >= ad or EOF
            while lo:
                ao, so, ho, no = parse_old(lo)
                if ao < ad:
                    lo = fo.readline()
                    continue
                if ao > ad:
                    added_w += 1
                    ld = fd.readline()
                    break
                # ao == ad
                if so != sd:
                    seq_changed += 1
                elif ho != hd:
                    header_only += 1
                    if no == nd:
                        header_only_format_only += 1
                else:
                    raise SystemExit(f"unclassified delta index {idx} {ad}")
                lo = fo.readline()
                ld = fd.readline()
                break
            else:
                # no more old rows
                added_w += 1
                ld = fd.readline()
    if len(W) != window_only + added_w + seq_changed + header_only:
        raise SystemExit(
            f"W partition broken: |W|={len(W)} parts="
            f"{window_only + added_w + seq_changed + header_only}"
        )
    elapsed = time.perf_counter() - t0
    out = {
        "W_abs": len(W),
        "W_sequence_changed": seq_changed,
        "W_header_only_changed": header_only,
        "W_header_only_format_only": header_only_format_only,
        "W_added": added_w,
        "W_window_only": window_only,
        "wall_s": elapsed,
    }
    _atomic_write_text(work / "stage_w.json", json.dumps(out, indent=2) + "\n")
    _mark(
        f"stage_w_end W_abs={len(W)} sequence_changed={seq_changed} "
        f"header_only_changed={header_only} added={added_w} window_only={window_only} "
        f"W_header_only_format_only={header_only_format_only} wall_s={elapsed:.3f}"
    )
    return out


def xml03_name_stats(xml_path: Path, work: Path) -> dict:
    """Original iterparse + elem.clear() loop (unchanged)."""
    _mark("stage_xml03_start")
    t0 = time.perf_counter()
    n_name = n_not_cluster = n_has_doubled_backslash = 0
    with open_text(xml_path) as xml_handle:
        for _event, elem in ET.iterparse(xml_handle, events=("end",)):
            if local(elem.tag) != "entry":
                continue
            for child in elem:
                if local(child.tag) == "name" and child.text:
                    raw = child.text.strip()
                    n_name += 1
                    if not raw.startswith("Cluster: "):
                        n_not_cluster += 1
                    if "\\\\" in raw:
                        n_has_doubled_backslash += 1
                    break
            elem.clear()
    elapsed = time.perf_counter() - t0
    out = {
        "xml03_names": n_name,
        "xml03_not_starting_Cluster": n_not_cluster,
        "xml03_containing_doubled_backslash": n_has_doubled_backslash,
        "wall_s": elapsed,
    }
    _atomic_write_text(work / "stage_xml03.json", json.dumps(out, indent=2) + "\n")
    _mark(
        f"xml03_names={n_name} not_starting_Cluster={n_not_cluster} "
        f"containing_doubled_backslash={n_has_doubled_backslash}"
    )
    _mark(f"stage_xml03_end wall_s={elapsed:.3f}")
    return out


def write_pair_report(
    out_path: Path,
    *,
    n0: int,
    L0: int,
    md5_03: str,
    xml: dict,
    ac: dict,
    w: dict,
) -> None:
    _mark("stage_pair_start")
    text = (
        "\n".join(
            [
                "label: exploratory",
                "pair: 2026_03 -> 2026_04",
                f"2026_03_n: {n0}",
                f"2026_03_L: {L0}",
                f"2026_03_md5: {md5_03}",
                f"xml03_names: {xml['xml03_names']}",
                f"xml03_not_starting_Cluster: {xml['xml03_not_starting_Cluster']}",
                f"xml03_containing_doubled_backslash: {xml['xml03_containing_doubled_backslash']}",
                f"AC_added: {ac['AC_added']}",
                f"AC_removed: {ac['AC_removed']}",
                f"AC_sequence_changed: {ac['AC_sequence_changed']}",
                f"W_abs: {w['W_abs']}",
                f"W_sequence_changed: {w['W_sequence_changed']}",
                f"W_header_only_changed: {w['W_header_only_changed']}",
                f"W_header_only_format_only: {w['W_header_only_format_only']}",
                f"W_added: {w['W_added']}",
                f"W_window_only: {w['W_window_only']}",
            ]
        )
        + "\n"
    )
    _atomic_write_text(out_path, text)
    _mark("pair_report_written")
    _mark(f"stage_pair_end path={out_path}")


def run_pair(
    fa03: Path,
    fa04: Path,
    xml03: Path | None,
    out_dir: Path,
    before: int = 48,
    after: int = 36,
    pair_name: str = "PAIR_2026_03_2026_04.txt",
    skip_xml: bool = False,
) -> Path:
    """Full streaming pipeline. xml03 optional when skip_xml (tests)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    work = out_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    _mark("s3=false")
    _mark("speed_claim=false")
    _mark("label=exploratory")
    _mark("task=pair_stream")

    if skip_xml or xml03 is None:
        xml = {
            "xml03_names": 0,
            "xml03_not_starting_Cluster": 0,
            "xml03_containing_doubled_backslash": 0,
        }
        _atomic_write_text(work / "stage_xml03.json", json.dumps(xml, indent=2) + "\n")
    else:
        xml = xml03_name_stats(xml03, work)

    old = index_release(fa03, work, "old")
    new = index_release(fa04, work, "new")
    check_o7(old, "old", work)
    check_o7(new, "new", work)
    delta, n_rec = compute_delta_nrec(old, new, before, after, work)
    ac = accession_churn(old, new, work)
    w = classify_w(old, new, delta, n_rec, work)
    pair_path = out_dir / pair_name
    write_pair_report(pair_path, n0=old.n, L0=old.L, md5_03=old.md5, xml=xml, ac=ac, w=w)
    return pair_path


def reference_pair(
    fa03: Path,
    fa04: Path,
    xml03: Path | None,
    out_dir: Path,
    before: int = 48,
    after: int = 36,
    pair_name: str = "PAIR_R.txt",
    skip_xml: bool = False,
) -> tuple[Path, set[int], set[int]]:
    """In-memory reference R: read_fasta_fast + selection + original classification."""
    out_dir.mkdir(parents=True, exist_ok=True)
    _mark("task=pair_reference_R")
    if skip_xml or xml03 is None:
        xml = {
            "xml03_names": 0,
            "xml03_not_starting_Cluster": 0,
            "xml03_containing_doubled_backslash": 0,
        }
    else:
        xml = xml03_name_stats(xml03, out_dir)

    e0 = F.read_fasta_fast(fa03)
    e1 = F.read_fasta_fast(fa04)
    n0 = len(e0)
    L0 = sum(len(r[2]) for r in e0)
    md5 = hashlib.md5()
    with fa03.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            md5.update(chunk)
    md5_03 = md5.hexdigest()

    old_by = {r[0]: r for r in e0}
    new_by = {r[0]: r for r in e1}
    added = set(new_by) - set(old_by)
    removed = set(old_by) - set(new_by)
    common = set(new_by) & set(old_by)
    seq_changed_ac = [a for a in common if old_by[a][2] != new_by[a][2]]
    ac = {
        "AC_added": len(added),
        "AC_removed": len(removed),
        "AC_sequence_changed": len(seq_changed_ac),
    }

    sel = maintained_nrec.selection(e0, e1, before, after)
    delta = set(sel["delta"])
    n_rec = set(sel["n_rec"])
    W = delta | n_rec
    old_token = {r[0]: r for r in e0}
    seq_changed = header_only = added_w = window_only = 0
    header_only_format_only = 0
    for i in W:
        acc, header, seq = e1[i]
        if i in n_rec and i not in delta:
            window_only += 1
            continue
        old = old_token.get(acc)
        if old is None:
            added_w += 1
        elif old[2] != seq:
            seq_changed += 1
        elif old[1] != header:
            header_only += 1
            if norm_header(old[1]) == norm_header(header):
                header_only_format_only += 1
        else:
            raise SystemExit(f"unclassified delta index {i} {acc}")
    w = {
        "W_abs": len(W),
        "W_sequence_changed": seq_changed,
        "W_header_only_changed": header_only,
        "W_header_only_format_only": header_only_format_only,
        "W_added": added_w,
        "W_window_only": window_only,
    }
    pair_path = out_dir / pair_name
    write_pair_report(pair_path, n0=n0, L0=L0, md5_03=md5_03, xml=xml, ac=ac, w=w)
    return pair_path, delta, n_rec


def main(argv: list[str]) -> int:
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fa03", type=Path, required=True)
    p.add_argument("--fa04", type=Path, required=True)
    p.add_argument("--xml03", type=Path, default=None)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--before", type=int, default=48)
    p.add_argument("--after", type=int, default=36)
    p.add_argument("--skip-xml", action="store_true")
    p.add_argument("--reference", action="store_true", help="run in-memory R instead")
    p.add_argument("--pair-name", default="PAIR_2026_03_2026_04.txt")
    args = p.parse_args(argv)
    if args.reference:
        reference_pair(
            args.fa03,
            args.fa04,
            args.xml03,
            args.out,
            args.before,
            args.after,
            args.pair_name,
            skip_xml=args.skip_xml or args.xml03 is None,
        )
    else:
        run_pair(
            args.fa03,
            args.fa04,
            args.xml03,
            args.out,
            args.before,
            args.after,
            args.pair_name,
            skip_xml=args.skip_xml or args.xml03 is None,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

"""Release-index format (HRIDX001).

Persists identity digests and sequence lengths for one parsed FASTA so
``nrec.sigma`` can run without the old sequences. The only parser is
``fast_update.read_fasta_fast``, called on a snapshot of the bytes that were
hashed. ``halo.update`` is not imported.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import os
import struct
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
sys.path.insert(0, str(_ROOT / "engineering"))
sys.path.insert(0, str(_ROOT / "nrec"))
sys.path.insert(0, str(_HERE))

import fast_update  # noqa: E402
import nrec  # noqa: E402
from contract import ContractError, check_records, diamond_id, entry_hash  # noqa: E402

MAGIC = b"HRIDX001"
SCHEMA = 1

# Documentation of the frozen parser. Load does not treat this prose as a pin.
_PARSER_RULE = (
    "gzip-by-suffix; utf-8; split on \\n>; id = first whitespace token; "
    "sequence newlines removed; hash over the full header line"
)

_U32 = 0xFFFFFFFF
_U64 = 0xFFFFFFFFFFFFFFFF
_HEADER_ARGS = {"sort_keys": True, "separators": (",", ":"), "ensure_ascii": True}


class ReleaseIndex:
    """Loaded index. Sequences and full headers are not retained.

    ``pos`` maps an identity digest to its file order. It is assigned only
    after identifier uniqueness and digest uniqueness have both returned.
    """

    __slots__ = (
        "identities",
        "lengths",
        "pos",
        "source_sha256",
        "source_suffix_gz",
        "n",
    )

    def __init__(
        self,
        identities: list[bytes],
        lengths: list[int],
        pos: dict[bytes, int],
        source_sha256: str,
        source_suffix_gz: bool,
        n: int,
    ) -> None:
        self.identities = identities
        self.lengths = lengths
        self.pos = pos
        self.source_sha256 = source_sha256
        self.source_suffix_gz = source_suffix_gz
        self.n = n


def _pin(fn: object) -> str:
    return hashlib.sha256(inspect.getsource(fn).encode("utf-8")).hexdigest()


def source_pins() -> dict[str, str]:
    """SHA-256 of inspect.getsource for read_fasta_fast, entry_hash, diamond_id, check_records, sigma.

    Keys: src_read_fasta_fast, src_entry_hash, src_diamond_id, src_check_records, src_sigma.
    """
    return {
        "src_read_fasta_fast": _pin(fast_update.read_fasta_fast),
        "src_entry_hash": _pin(entry_hash),
        "src_diamond_id": _pin(diamond_id),
        "src_check_records": _pin(check_records),
        "src_sigma": _pin(nrec.sigma),
    }


def capture(path: Path, scratch: Path, stem: str = "snap") -> tuple[bytes, str, list]:
    """Read ``path`` once. SHA-256 those bytes. Write that buffer to ``scratch / (stem + path.suffix)``
    and call ``read_fasta_fast`` on the snapshot. The suffix is ``path.suffix``, case-sensitive.
    """
    path = Path(path)
    scratch = Path(scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    snapshot = scratch / (stem + path.suffix)
    snapshot.write_bytes(raw)
    records = fast_update.read_fasta_fast(snapshot)
    return raw, digest, records


def _unique(keys: list, kind: str) -> dict:
    """First-index map. A repeated key raises; it does not overwrite."""
    found: dict = {}
    for k, key in enumerate(keys):
        j = found.setdefault(key, k)
        if j != k:
            raise ContractError(f"{kind}: duplicate at records {j} and {k}")
    return found


def bind_records(records, kind: str) -> tuple[list[str], list[bytes], list[int]]:
    """check_records(records, kind, hashes=False) then one entry_hash loop with setdefault.

    Ids are finished before digest insertion. Return ids, digests, lengths.
    """
    check_records(records, kind, hashes=False)
    ids: list[str] = []
    digests: list[bytes] = []
    lengths: list[int] = []
    seen: dict[bytes, int] = {}
    for k, (ident, header, seq) in enumerate(records):
        digest = entry_hash(header, seq)
        j = seen.setdefault(digest, k)
        if j != k:
            raise ContractError(f"{kind}: duplicate entry hash at records {j} and {k}")
        ids.append(ident)
        digests.append(digest)
        lengths.append(len(seq))
    return ids, digests, lengths


def _pack_body(ids: list[str], digests: list[bytes], lengths: list[int]) -> bytes:
    if not (len(ids) == len(digests) == len(lengths)):
        raise ContractError("release index: record arrays differ in length")
    out = bytearray()
    for ident, digest, length in zip(ids, digests, lengths):
        if len(digest) != 32:
            raise ContractError("release index: identity digest is not 32 bytes")
        raw_id = ident.encode("utf-8")
        n_id = len(raw_id)
        if n_id == 0:
            raise ContractError("release index: empty identifier")
        if n_id > _U32:
            raise ContractError("release index: identifier exceeds uint32")
        if type(length) is not int or length <= 0:
            raise ContractError("release index: empty sequence")
        if length > _U64:
            raise ContractError("release index: sequence length exceeds uint64")
        out += digest
        out += struct.pack("<I", n_id)
        out += raw_id
        out += struct.pack("<Q", length)
    return bytes(out)


def _publish(out: Path, payload: bytes) -> None:
    provisional = out.with_name(out.name + ".provisional")
    try:
        with provisional.open("wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(provisional, out)
    except Exception:
        try:
            provisional.unlink()
        except OSError:
            pass
        raise


def encode_index(
    source_sha256: str,
    source_suffix_gz: bool,
    ids: list[str],
    digests: list[bytes],
    lengths: list[int],
) -> bytes:
    """Index bytes for arrays already in memory. Does not read a FASTA."""
    body = _pack_body(ids, digests, lengths)
    header = {
        "kind": "release_index",
        "schema": SCHEMA,
        "source_sha256": source_sha256,
        "source_suffix_gz": source_suffix_gz,
        "parser_rule": _PARSER_RULE,
        "identity_rule": fast_update.IDENTITY_RULE,
        "radii": [16, 32],
        "n": len(digests),
        "body_sha256": hashlib.sha256(body).hexdigest(),
    }
    header.update(source_pins())
    encoded = json.dumps(header, **_HEADER_ARGS).encode("ascii")
    return MAGIC + struct.pack("<I", len(encoded)) + encoded + body


def build_index(fasta: Path, out: Path, scratch: Path) -> dict:
    """Capture, check, and entry-hash once, then publish ``encode_index`` of those arrays.

    Returns ``n``, the file size under ``bytes``, ``source_sha256``, and ``path``.
    """
    fasta = Path(fasta)
    out = Path(out)
    _raw, source_sha256, records = capture(fasta, scratch, "build")
    ids, digests, lengths = bind_records(records, "release")
    payload = encode_index(source_sha256, fasta.suffix == ".gz", ids, digests, lengths)
    _publish(out, payload)
    return {
        "n": len(digests),
        "bytes": out.stat().st_size,
        "source_sha256": source_sha256,
        "path": out,
    }


def _header_dict(raw: bytes) -> tuple[dict, bytes]:
    if len(raw) < 8 or raw[:8] != MAGIC:
        raise ContractError("release index: bad magic")
    if len(raw) < 12:
        raise ContractError("release index: truncated header")
    (header_len,) = struct.unpack_from("<I", raw, 8)
    end = 12 + header_len
    if end > len(raw):
        raise ContractError("release index: truncated header")
    header = json.loads(raw[12:end])
    if type(header) is not dict:
        raise ContractError("release index: header is not an object")
    return header, raw[end:]


def _check_preamble(header: dict, live_sha256: str, live_suffix_gz: bool) -> tuple[int, str, bool]:
    if header.get("kind") != "release_index":
        raise ContractError("release index: kind is not release_index")
    if type(header.get("schema")) is not int or header["schema"] != SCHEMA:
        raise ContractError("release index: schema is not 1")
    radii = header.get("radii")
    if (
        type(radii) is not list
        or len(radii) != 2
        or type(radii[0]) is not int
        or type(radii[1]) is not int
        or radii != [16, 32]
    ):
        raise ContractError("release index: radii are not [16, 32]")
    if header.get("identity_rule") != fast_update.IDENTITY_RULE:
        raise ContractError("release index: identity_rule mismatch")
    # parser_rule is documentation. A different string is not a refusal.
    if type(header.get("parser_rule")) is not str:
        raise ContractError("release index: parser_rule missing")
    for key, expect in source_pins().items():
        if header.get(key) != expect:
            raise ContractError(f"release index: {key} does not match the running function")
    stored = header.get("source_sha256")
    if type(stored) is not str or stored != live_sha256:
        raise ContractError("release index: live source hash mismatch")
    flag = header.get("source_suffix_gz")
    if type(flag) is not bool or flag != live_suffix_gz:
        raise ContractError("release index: source suffix flag mismatch")
    n_header = header.get("n")
    if type(n_header) is not int or n_header < 0:
        raise ContractError("release index: bad n")
    return n_header, stored, flag


def _walk(body: bytes, n: int) -> tuple[list[str], list[bytes], list[int]]:
    ids: list[str] = []
    digests: list[bytes] = []
    lengths: list[int] = []
    p = 0
    total = len(body)
    for k in range(n):
        if p + 36 > total:
            raise ContractError(f"release index: truncated record {k}")
        digest = body[p:p + 32]
        p += 32
        (n_id,) = struct.unpack_from("<I", body, p)
        p += 4
        if n_id == 0:
            raise ContractError(f"release index: record {k} has an empty identifier")
        if p + n_id + 8 > total:
            raise ContractError(f"release index: truncated record {k}")
        try:
            ident = body[p:p + n_id].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ContractError(f"release index: record {k}: identifier is not utf-8") from exc
        p += n_id
        (length,) = struct.unpack_from("<Q", body, p)
        p += 8
        if length == 0:
            raise ContractError(f"release index: record {k} has an empty sequence")
        printed = diamond_id(ident)
        if printed != ident:
            raise ContractError(
                f"release index: record {k}: stored id {ident!r} differs from DIAMOND's printed id {printed!r}"
            )
        ids.append(ident)
        digests.append(digest)
        lengths.append(length)
    if p != total:
        raise ContractError("release index: trailing body bytes")
    return ids, digests, lengths


def _load_index(path: Path, live_sha256: str, live_suffix_gz: bool, reference_n: int) -> ReleaseIndex:
    raw = Path(path).read_bytes()
    header, body = _header_dict(raw)
    n_header, stored, flag = _check_preamble(header, live_sha256, live_suffix_gz)
    want = header.get("body_sha256")
    if type(want) is not str or want != hashlib.sha256(body).hexdigest():
        raise ContractError("release index: body checksum mismatch")
    ids, identities, lengths = _walk(body, n_header)
    n = len(identities)
    if n != n_header:
        raise ContractError("release index: record count does not match n")
    if reference_n != n:
        raise ContractError(f"release index: reference_n {reference_n} does not equal n {n}")
    _unique(ids, "identifier")
    pos = _unique(identities, "digest")
    return ReleaseIndex(
        identities=identities,
        lengths=lengths,
        pos=pos,
        source_sha256=stored,
        source_suffix_gz=flag,
        n=n,
    )


def load_index(path: Path, *, live_sha256: str, live_suffix_gz: bool, reference_n: int) -> ReleaseIndex:
    """ContractError on magic/JSON/framing/pin/body/n/live hash/suffix/reference_n/empty/duplicate.

    setdefault for ids then digests BEFORE pos is kept. Do not open a FASTA. Do not fall back to parsing.
    struct.error and JSONDecodeError become ContractError. Recompute source pins from the imported functions.
    """
    try:
        return _load_index(path, live_sha256, live_suffix_gz, reference_n)
    except struct.error as exc:
        raise ContractError(f"release index: framing: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ContractError(f"release index: header: {exc}") from exc


def select_sets(old: ReleaseIndex, new_digests: list[bytes], new_lengths: list[int]) -> dict:
    """Full nrec.sigma on every retained entry, radii 16, 32 written at the call.

    H1 = set(new_digests) ONCE. removed = [j for j,h in enumerate(old.identities) if h not in H1].
    Return delta:set[int], n_rec:set[int], removed:list[int], sigma_calls:int.
    Do not call nrec.nrec, selection, diff_fast, contexts_fast, or hashes.
    """
    if len(new_digests) != len(new_lengths):
        raise ContractError("release index: new digest and length counts differ")
    delta: set[int] = set()
    n_rec: set[int] = set()
    sigma_calls = 0
    for i, digest in enumerate(new_digests):
        j = old.pos.get(digest)
        if j is None:
            delta.add(i)
            continue
        old_sig = nrec.sigma(old.identities, old.lengths, j, 16, 32)
        new_sig = nrec.sigma(new_digests, new_lengths, i, 16, 32)
        sigma_calls += 2
        if old_sig != new_sig:
            n_rec.add(i)
    H1 = set(new_digests)
    removed = [j for j, digest in enumerate(old.identities) if digest not in H1]
    return {"delta": delta, "n_rec": n_rec, "removed": removed, "sigma_calls": sigma_calls}

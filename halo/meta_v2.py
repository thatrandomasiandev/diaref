"""Schema-2 release index (HRIDX002).

A new file identity. The schema-1 loader is not modified and is not taught
this magic. Logical contents are the identifier, the 32-byte identity, and
the sequence length. Raw bytes are not the schema-1 layout.

``parse_captured`` reads a buffer the caller has already hashed. It does not
read a path. ``entry_digest`` updates SHA-256 from the UTF-8 header, one
``0x0A`` byte, and the UTF-8 sequence. Those are the same bytes as
``contract.entry_hash``. This module does not wrap ``diamond_id``,
``check_records``, or ``nrec.sigma``; the header pins are
``inspect.getsource`` of the imported functions.
"""
from __future__ import annotations

import gzip
import hashlib
import inspect
import json
import os
import struct
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
sys.path.insert(0, str(_ROOT / "nrec"))
sys.path.insert(0, str(_HERE))

import nrec  # noqa: E402
from contract import ContractError, check_records, diamond_id  # noqa: E402

MAGIC = b"HRIDX002"
SCHEMA = 2
_SCHEMA1_MAGIC = b"HRIDX001"

IDENTITY_RULE = "sha256; update(utf-8(header)); update(0x0a); update(utf-8(sequence)); digest"
PARSER_RULE = (
    "gzip iff gzip_suffix; strict utf-8; split on \\n>; drop empty chunks; "
    "strip one leading >; identifier = header.split()[0]; "
    "sequence drops \\n and keeps \\r"
)

_U32 = 0xFFFFFFFF
_U64 = 0xFFFFFFFFFFFFFFFF
_HEADER_ARGS = {"sort_keys": True, "separators": (",", ":"), "ensure_ascii": True}
_RECORD_PREFIX = 44  # 32 digest + uint64 length + uint32 identifier length


class Schema2Index:
    """Loaded schema-2 index. Sequences and full headers are not retained.

    ``identities`` are the 32-byte digests. ``pos`` maps a digest to file
    order and is assigned only after identifier uniqueness and digest
    uniqueness have both returned.
    """

    __slots__ = (
        "ids",
        "identities",
        "lengths",
        "pos",
        "source_sha256",
        "source_suffix_gz",
        "n",
    )

    def __init__(
        self,
        ids: list[str],
        identities: list[bytes],
        lengths: list[int],
        pos: dict[bytes, int],
        source_sha256: str,
        source_suffix_gz: bool,
        n: int,
    ) -> None:
        self.ids = ids
        self.identities = identities
        self.lengths = lengths
        self.pos = pos
        self.source_sha256 = source_sha256
        self.source_suffix_gz = source_suffix_gz
        self.n = n


def parse_captured(raw: bytes, *, gzip_suffix: bool) -> list[tuple[str, str, str]]:
    """Qualified FASTA normalization on ``raw``.

    ``gzip.decompress`` runs only when ``gzip_suffix`` is true. Decode is
    strict UTF-8. Split is ``\\n>``. An empty chunk is dropped. One leading
    ``>`` is stripped. The identifier is ``header.split()[0]``. The sequence
    has ``\\n`` removed and ``\\r`` kept. This function does not read a path.
    """
    if type(gzip_suffix) is not bool:
        raise ContractError("schema 2: gzip_suffix is not a bool")
    text = (gzip.decompress(raw) if gzip_suffix else raw).decode("utf-8")
    out: list[tuple[str, str, str]] = []
    for chunk in text.split("\n>"):
        if not chunk:
            continue
        if chunk[0] == ">":
            chunk = chunk[1:]
        head, _, rest = chunk.partition("\n")
        out.append((head.split()[0], head, rest.replace("\n", "")))
    return out


def entry_digest(header: str, sequence: str) -> bytes:
    """SHA-256 of UTF-8(header), one 0x0A byte, then UTF-8(sequence)."""
    digest = hashlib.sha256()
    digest.update(header.encode("utf-8"))
    digest.update(b"\n")
    digest.update(sequence.encode("utf-8"))
    return digest.digest()


def _pin(fn: object) -> str:
    return hashlib.sha256(inspect.getsource(fn).encode("utf-8")).hexdigest()


def source_pins() -> dict[str, str]:
    """SHA-256 of inspect.getsource for the parser, the digest, and the three unmodified functions.

    The imported functions are pinned directly. They are not wrapped.
    """
    return {
        "src_parse_captured": _pin(parse_captured),
        "src_entry_digest": _pin(entry_digest),
        "src_diamond_id": _pin(diamond_id),
        "src_check_records": _pin(check_records),
        "src_sigma": _pin(nrec.sigma),
    }


def bind(records, kind: str = "release") -> tuple[list[str], list[bytes], list[int]]:
    """``check_records(..., hashes=False)`` to completion, then one digest per record.

    A repeated identifier is raised by ``check_records`` before any digest is
    inserted. A repeated digest is refused after that pass returns.
    """
    check_records(records, kind, hashes=False)
    ids: list[str] = []
    digests: list[bytes] = []
    lengths: list[int] = []
    seen: dict[bytes, int] = {}
    for k, (ident, header, seq) in enumerate(records):
        digest = entry_digest(header, seq)
        j = seen.setdefault(digest, k)
        if j != k:
            raise ContractError(f"{kind}: duplicate entry hash at records {j} and {k}")
        ids.append(ident)
        digests.append(digest)
        lengths.append(len(seq))
    return ids, digests, lengths


def _unique(keys: list, kind: str) -> dict:
    """First-index map. Identifier uniqueness is a separate call from digest uniqueness."""
    found: dict = {}
    noun = "identifier" if kind == "identifier" else "digest"
    for k, key in enumerate(keys):
        j = found.setdefault(key, k)
        if j != k:
            raise ContractError(f"schema 2: duplicate {noun} at records {j} and {k}")
    return found


def _pack_body(ids: list[str], digests: list[bytes], lengths: list[int]) -> bytes:
    if not (len(ids) == len(digests) == len(lengths)):
        raise ContractError("schema 2: record arrays differ in length")
    out = bytearray()
    for ident, digest, length in zip(ids, digests, lengths):
        if type(digest) is not bytes or len(digest) != 32:
            raise ContractError("schema 2: identity digest is not 32 bytes")
        raw_id = ident.encode("utf-8")
        n_id = len(raw_id)
        if n_id == 0:
            raise ContractError("schema 2: record has an empty identifier")
        printed = diamond_id(ident)
        if printed != ident:
            raise ContractError(
                f"schema 2: stored id {ident!r} differs from the printed id {printed!r}"
            )
        if n_id > _U32:
            raise ContractError("schema 2: identifier exceeds uint32")
        if type(length) is not int or length <= 0:
            raise ContractError("schema 2: record has an empty sequence")
        if length > _U64:
            raise ContractError("schema 2: sequence length exceeds uint64")
        out += digest
        out += struct.pack("<Q", length)
        out += struct.pack("<I", n_id)
        out += raw_id
    return bytes(out)


def encode_schema2(
    source_sha256: str,
    source_suffix_gz: bool,
    ids: list[str],
    digests: list[bytes],
    lengths: list[int],
) -> bytes:
    """Schema-2 bytes for arrays already in memory. Does not read a FASTA and does not rename."""
    if type(source_suffix_gz) is not bool:
        raise ContractError("schema 2: gzip flag is not a bool")
    if type(source_sha256) is not str or not source_sha256:
        raise ContractError("schema 2: source hash is not a string")
    body = _pack_body(ids, digests, lengths)
    header = {
        "kind": "release_index",
        "schema": SCHEMA,
        "source_sha256": source_sha256,
        "source_suffix_gz": source_suffix_gz,
        "parser_rule": PARSER_RULE,
        "identity_rule": IDENTITY_RULE,
        "radii": [16, 32],
        "n": len(digests),
        "body_sha256": hashlib.sha256(body).hexdigest(),
    }
    header.update(source_pins())
    encoded = json.dumps(header, **_HEADER_ARGS).encode("ascii")
    return MAGIC + struct.pack("<I", len(encoded)) + encoded + body


def _fsync_write(path: Path, data: bytes) -> None:
    with path.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def _open(raw: bytes) -> tuple[dict, bytes]:
    if len(raw) < 8:
        raise ContractError("schema 2: interrupted short file")
    magic = raw[:8]
    if magic == _SCHEMA1_MAGIC:
        raise ContractError("schema 2: refuses HRIDX001")
    if magic != MAGIC:
        raise ContractError("schema 2: bad magic")
    if len(raw) < 12:
        raise ContractError("schema 2: interrupted short file")
    (header_len,) = struct.unpack_from("<I", raw, 8)
    end = 12 + header_len
    if end > len(raw):
        raise ContractError("schema 2: interrupted short file")
    try:
        header = json.loads(raw[12:end])
    except json.JSONDecodeError as exc:
        raise ContractError(f"schema 2: header: {exc}") from exc
    if type(header) is not dict:
        raise ContractError("schema 2: header is not an object")
    return header, raw[end:]


def _check_preamble(header: dict, live_sha256: str, live_suffix_gz: bool) -> tuple[int, str, bool]:
    if header.get("kind") != "release_index":
        raise ContractError("schema 2: kind is not release_index")
    if type(header.get("schema")) is not int or header["schema"] != SCHEMA:
        raise ContractError("schema 2: schema is not 2")
    radii = header.get("radii")
    if (
        type(radii) is not list
        or len(radii) != 2
        or type(radii[0]) is not int
        or type(radii[1]) is not int
        or radii != [16, 32]
    ):
        raise ContractError("schema 2: radii are not [16, 32]")
    if header.get("identity_rule") != IDENTITY_RULE:
        raise ContractError("schema 2: identity_rule mismatch")
    if type(header.get("parser_rule")) is not str:
        raise ContractError("schema 2: parser_rule missing")
    for key, expect in source_pins().items():
        if header.get(key) != expect:
            raise ContractError(f"schema 2: {key} does not match the running function")
    stored = header.get("source_sha256")
    if type(stored) is not str or stored != live_sha256:
        raise ContractError("schema 2: stale source hash")
    flag = header.get("source_suffix_gz")
    if type(flag) is not bool or flag != live_suffix_gz:
        raise ContractError("schema 2: source suffix flag mismatch")
    n_header = header.get("n")
    if type(n_header) is not int or n_header < 0:
        raise ContractError("schema 2: bad n")
    return n_header, stored, flag


def _walk(body: bytes, n: int) -> tuple[list[str], list[bytes], list[int]]:
    ids: list[str] = []
    digests: list[bytes] = []
    lengths: list[int] = []
    p = 0
    total = len(body)
    for k in range(n):
        if p + _RECORD_PREFIX > total:
            raise ContractError(f"schema 2: truncated body at record {k}")
        digest = body[p:p + 32]
        p += 32
        (length,) = struct.unpack_from("<Q", body, p)
        p += 8
        (n_id,) = struct.unpack_from("<I", body, p)
        p += 4
        if n_id == 0:
            raise ContractError(f"schema 2: record {k} has an empty identifier")
        if p + n_id > total:
            raise ContractError(f"schema 2: truncated body at record {k}")
        try:
            ident = body[p:p + n_id].decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ContractError(f"schema 2: record {k}: identifier is not utf-8") from exc
        p += n_id
        if length == 0:
            raise ContractError(f"schema 2: record {k} has an empty sequence")
        printed = diamond_id(ident)
        if printed != ident:
            raise ContractError(
                f"schema 2: record {k}: stored id {ident!r} differs from the printed id {printed!r}"
            )
        ids.append(ident)
        digests.append(digest)
        lengths.append(length)
    if p != total:
        raise ContractError("schema 2: trailing body bytes")
    return ids, digests, lengths


def _load(path: Path, live_sha256: str, live_suffix_gz: bool, reference_n: int) -> Schema2Index:
    if type(live_sha256) is not str or not live_sha256:
        raise ContractError("schema 2: live source hash is not a string")
    if type(live_suffix_gz) is not bool:
        raise ContractError("schema 2: gzip flag is not a bool")
    if type(reference_n) is not int:
        raise ContractError("schema 2: reference_n is not an int")
    raw = Path(path).read_bytes()
    header, body = _open(raw)
    n_header, stored, flag = _check_preamble(header, live_sha256, live_suffix_gz)
    want = header.get("body_sha256")
    if type(want) is not str or want != hashlib.sha256(body).hexdigest():
        raise ContractError("schema 2: header/body hash mismatch")
    ids, identities, lengths = _walk(body, n_header)
    n = len(identities)
    if n != n_header:
        raise ContractError("schema 2: record count does not match n")
    if reference_n != n:
        raise ContractError(f"schema 2: reference_n {reference_n} does not equal n {n}")
    _unique(ids, "identifier")
    pos = _unique(identities, "digest")
    return Schema2Index(
        ids=ids,
        identities=identities,
        lengths=lengths,
        pos=pos,
        source_sha256=stored,
        source_suffix_gz=flag,
        n=n,
    )


def load_schema2(path: Path, *, live_sha256: str, live_suffix_gz: bool, reference_n: int) -> Schema2Index:
    """Load one schema-2 file. Refuses HRIDX001, any schema other than 2, a stale source hash, a wrong ``n``, and a pin mismatch.

    Also refuses a bad magic, an interrupted short file, a truncated body,
    trailing bytes, a duplicate identifier, a duplicate digest, an empty
    record, and a header/body hash mismatch. Does not rename. ``struct.error``
    and ``JSONDecodeError`` become ``ContractError``.
    """
    try:
        return _load(path, live_sha256, live_suffix_gz, reference_n)
    except struct.error as exc:
        raise ContractError(f"schema 2: framing: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ContractError(f"schema 2: header: {exc}") from exc


def publish_schema2(
    out: Path,
    payload: bytes,
    *,
    scratch: Path,
    live_sha256: str,
    live_suffix_gz: bool,
    reference_n: int,
    expect_ids: list[str] | None = None,
    expect_identities: list[bytes] | None = None,
    expect_lengths: list[int] | None = None,
) -> Schema2Index:
    """Fsync a provisional file under ``scratch`` and rename it onto ``out`` only after ``load_schema2`` accepts it.

    A refusal unlinks the provisional and leaves ``out`` unreplaced.
    """
    out = Path(out)
    scratch = Path(scratch)
    scratch.mkdir(parents=True, exist_ok=True)
    provisional = scratch / (out.name + ".provisional")
    staged = False
    try:
        staged = True
        _fsync_write(provisional, payload)
        loaded = load_schema2(
            provisional,
            live_sha256=live_sha256,
            live_suffix_gz=live_suffix_gz,
            reference_n=reference_n,
        )
        if expect_ids is not None and loaded.ids != list(expect_ids):
            raise ContractError("schema 2: provisional identifiers do not match")
        if expect_identities is not None and loaded.identities != list(expect_identities):
            raise ContractError("schema 2: provisional identities do not match")
        if expect_lengths is not None and loaded.lengths != list(expect_lengths):
            raise ContractError("schema 2: provisional lengths do not match")
        out.parent.mkdir(parents=True, exist_ok=True)
        os.replace(provisional, out)
        staged = False
        return loaded
    except Exception:
        if staged:
            try:
                provisional.unlink()
            except OSError:
                pass
        raise


def build_schema2(raw: bytes, *, gzip_suffix: bool, out: Path, scratch: Path) -> dict:
    """Hash ``raw``, parse that buffer, bind it, and publish one schema-2 file.

    The hash is of the buffer that ``parse_captured`` receives. No path is
    read here. A refusal happens before ``out`` is renamed.
    """
    if type(raw) is not bytes:
        raise ContractError("schema 2: raw is not bytes")
    out = Path(out)
    source = hashlib.sha256(raw).hexdigest()
    records = parse_captured(raw, gzip_suffix=gzip_suffix)
    ids, digests, lengths = bind(records, "release")
    payload = encode_schema2(source, gzip_suffix, ids, digests, lengths)
    publish_schema2(
        out,
        payload,
        scratch=scratch,
        live_sha256=source,
        live_suffix_gz=gzip_suffix,
        reference_n=len(ids),
        expect_ids=ids,
        expect_identities=digests,
        expect_lengths=lengths,
    )
    return {
        "schema": SCHEMA,
        "n": len(ids),
        "bytes": out.stat().st_size,
        "source_sha256": source,
        "path": out,
    }

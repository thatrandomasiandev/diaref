#!/usr/bin/env python3
"""Schema-2 logical checks.

NOT EXECUTED. Do not run this file on the Mac. The draft protocol runs
``python3 -I halo/test_meta_v2.py`` on a compute node, and only after a
registration file exists.

This file does not start a search. It compares ``parse_captured`` and
``entry_digest`` with ``read_fasta_fast`` and ``contract.entry_hash``, and it
compares ``select_sets`` on a loaded schema-2 index with ``select_sets`` on a
schema-1 ``ReleaseIndex`` built from the same arrays.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engineering"))
sys.path.insert(0, str(ROOT / "nrec"))
sys.path.insert(0, str(ROOT / "halo"))

import contract  # noqa: E402
import fast_update  # noqa: E402
import meta_v2  # noqa: E402
import ri_format  # noqa: E402

_JSON = {"sort_keys": True, "separators": (",", ":"), "ensure_ascii": True}
_SOURCE = "ab" * 32


def _frame(header: dict, body: bytes, *, rehash: bool) -> bytes:
    header = dict(header)
    if rehash:
        header["body_sha256"] = hashlib.sha256(body).hexdigest()
    encoded = json.dumps(header, **_JSON).encode("ascii")
    return meta_v2.MAGIC + struct.pack("<I", len(encoded)) + encoded + body


def _split(blob: bytes) -> tuple[dict, bytearray]:
    if blob[:8] != meta_v2.MAGIC:
        raise AssertionError("blob is not schema 2")
    (hlen,) = struct.unpack_from("<I", blob, 8)
    header = json.loads(blob[12:12 + hlen])
    return header, bytearray(blob[12 + hlen:])


def _one(source: str = _SOURCE) -> bytes:
    digest = meta_v2.entry_digest("a", "ACGT")
    return meta_v2.encode_schema2(source, False, ["a"], [digest], [4])


class Parser(unittest.TestCase):
    def oracle(self, raw: bytes, *, gzip_suffix: bool):
        got = meta_v2.parse_captured(raw, gzip_suffix=gzip_suffix)
        with tempfile.TemporaryDirectory() as tmp:
            name = "sample.fa.gz" if gzip_suffix else "sample.faa"
            path = Path(tmp) / name
            path.write_bytes(raw)
            expect = fast_update.read_fasta_fast(path)
        self.assertEqual(got, expect)
        return got

    def test_gzip_matches_qualified_parser(self):
        text = ">a desc\nACGT\n>b\nTTAA\n"
        raw = gzip.compress(text.encode("utf-8"))
        records = self.oracle(raw, gzip_suffix=True)
        ids, digests, lengths = meta_v2.bind(records, "release")
        self.assertEqual(ids, [ident for ident, _header, _seq in records])
        self.assertEqual(lengths, [len(seq) for _ident, _header, seq in records])
        hashed = [contract.entry_hash(header, seq) for _ident, header, seq in records]
        self.assertEqual(digests, hashed)
        self.assertEqual(digests, [meta_v2.entry_digest(header, seq) for _ident, header, seq in records])

    def test_header_first_delimiter(self):
        tabbed = "abc\trest"
        cut = min(i for i, char in enumerate(tabbed) if char in contract.ID_DELIMITERS)
        self.assertEqual(tabbed[cut], "\t")
        records = self.oracle(f">{tabbed}\nACGT\n".encode("utf-8"), gzip_suffix=False)
        ident, header, seq = records[0]
        self.assertEqual(ident, "abc")
        self.assertEqual(ident, contract.diamond_id(header))
        self.assertEqual(meta_v2.entry_digest(header, seq), contract.entry_hash(header, seq))
        meta_v2.bind(records, "release")

        marked = "abc\x01rest"
        cut = min(i for i, char in enumerate(marked) if char in contract.ID_DELIMITERS)
        self.assertEqual(marked[cut], "\x01")
        records = self.oracle(f">{marked}\nACGT\n".encode("utf-8"), gzip_suffix=False)
        self.assertEqual(records[0][0], marked)
        self.assertNotEqual(records[0][0], contract.diamond_id(records[0][1]))
        with self.assertRaisesRegex(contract.ContractError, "printed id"):
            meta_v2.bind(records, "release")

    def test_interior_newline(self):
        raw = b">a\nAC\nGT\n>b\nTT\n"
        records = self.oracle(raw, gzip_suffix=False)
        self.assertEqual(records[0][2], "ACGT")
        self.assertEqual(records[1][2], "TT")
        self.assertNotIn("\n", records[0][2])
        self.assertGreater(raw.count(b"\n"), 2)

    def test_missing_final_newline(self):
        raw = b">a desc\nACGT"
        self.assertFalse(raw.endswith(b"\n"))
        records = self.oracle(raw, gzip_suffix=False)
        self.assertEqual(records, [("a", "a desc", "ACGT")])

    def test_carriage_return_kept(self):
        raw = b">a\nAC\rGT\n"
        records = self.oracle(raw, gzip_suffix=False)
        self.assertEqual(records[0][2], "AC\rGT")
        self.assertIn("\r", records[0][2])

    def test_empty_records(self):
        self.assertEqual(self.oracle(b"", gzip_suffix=False), [])
        self.assertEqual(self.oracle(b"\n>a\nACGT\n", gzip_suffix=False), [("a", "a", "ACGT")])
        empty_seq = self.oracle(b">a\n\n>b\nTT\n", gzip_suffix=False)
        self.assertEqual(empty_seq[0][2], "")
        with self.assertRaisesRegex(contract.ContractError, "empty sequence"):
            meta_v2.bind(empty_seq, "release")
        with self.assertRaisesRegex(contract.ContractError, "empty identifier"):
            meta_v2.bind([("", "", "AC")], "release")
        raw = b">\nACGT\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "blank.faa"
            path.write_bytes(raw)
            with self.assertRaises(IndexError):
                fast_update.read_fasta_fast(path)
        with self.assertRaises(IndexError):
            meta_v2.parse_captured(raw, gzip_suffix=False)
        header, body = _split(_one())
        body[40:44] = struct.pack("<I", 0)
        payload = _frame(header, bytes(body), rehash=True)
        self.assert_kept(payload, "empty identifier", live_sha256=_SOURCE, reference_n=1)
        header, body = _split(_one())
        body[32:40] = struct.pack("<Q", 0)
        payload = _frame(header, bytes(body), rehash=True)
        self.assert_kept(payload, "empty sequence", live_sha256=_SOURCE, reference_n=1)

    def test_duplicate_identifier_before_duplicate_digest(self):
        records = [("a", "a", "AAAA"), ("a", "a", "AAAA")]
        self.assertEqual(meta_v2.entry_digest("a", "AAAA"), contract.entry_hash("a", "AAAA"))
        with self.assertRaisesRegex(contract.ContractError, "duplicate identifier") as caught:
            meta_v2.bind(records, "new release")
        self.assertNotIn("hash", str(caught.exception))
        self.assertNotIn("digest", str(caught.exception))
        digest = meta_v2.entry_digest("a", "AAAA")
        blob = meta_v2.encode_schema2(_SOURCE, False, ["a", "a"], [digest, digest], [4, 4])
        self.assert_kept(blob, "duplicate identifier", live_sha256=_SOURCE, reference_n=2)

    def test_duplicate_digest(self):
        records = [("a", "a", "AAAA"), ("b", "b", "CCCC")]
        contract.check_records(records, "new release", hashes=False)
        original = meta_v2.entry_digest
        try:
            meta_v2.entry_digest = lambda header, sequence: b"\x22" * 32
            with self.assertRaisesRegex(contract.ContractError, "duplicate entry hash") as caught:
                meta_v2.bind(records, "new release")
            self.assertNotIn("duplicate identifier", str(caught.exception))
        finally:
            meta_v2.entry_digest = original
        self.assertEqual(meta_v2.entry_digest("a", "AAAA"), contract.entry_hash("a", "AAAA"))
        planted = b"\x11" * 32
        blob = meta_v2.encode_schema2(_SOURCE, False, ["a", "b"], [planted, planted], [4, 4])
        self.assert_kept(blob, "duplicate digest", live_sha256=_SOURCE, reference_n=2)

    def assert_kept(self, payload: bytes, pattern: str, **kwargs) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "kept.idx"
            out.write_bytes(b"durable-bytes")
            kwargs.setdefault("live_sha256", _SOURCE)
            kwargs.setdefault("live_suffix_gz", False)
            kwargs.setdefault("reference_n", 1)
            with self.assertRaisesRegex(contract.ContractError, pattern):
                meta_v2.publish_schema2(out, payload, scratch=root / "scratch", **kwargs)
            self.assertEqual(out.read_bytes(), b"durable-bytes")
            self.assertEqual(list((root / "scratch").glob("*.provisional")), [])


class Loader(unittest.TestCase):
    def assert_kept(self, payload: bytes, pattern: str, **kwargs) -> None:
        Parser.assert_kept(self, payload, pattern, **kwargs)

    def test_bad_magic(self):
        self.assert_kept(b"HRIDX003", "bad magic")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.idx"
            path.write_bytes(b"HRIDX003" + b"\x00" * 16)
            with self.assertRaisesRegex(contract.ContractError, "bad magic"):
                meta_v2.load_schema2(path, live_sha256=_SOURCE, live_suffix_gz=False, reference_n=1)

    def test_truncated_body(self):
        header, body = _split(_one())
        payload = _frame(header, bytes(body[:-1]), rehash=True)
        self.assert_kept(payload, "truncated body", live_sha256=_SOURCE, reference_n=1)

    def test_trailing_body_bytes(self):
        header, body = _split(_one())
        payload = _frame(header, bytes(body) + b"\xff", rehash=True)
        self.assert_kept(payload, "trailing body bytes", live_sha256=_SOURCE, reference_n=1)

    def test_header_body_hash_mismatch(self):
        blob = bytearray(_one())
        blob[-1] ^= 0xFF
        self.assert_kept(bytes(blob), "header/body hash mismatch", live_sha256=_SOURCE, reference_n=1)

    def test_stale_source_hash(self):
        blob = _one()
        self.assert_kept(blob, "stale source hash", live_sha256="0" * 64, reference_n=1)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "stale.idx"
            path.write_bytes(blob)
            with self.assertRaisesRegex(contract.ContractError, "stale source hash"):
                meta_v2.load_schema2(path, live_sha256="0" * 64, live_suffix_gz=False, reference_n=1)

    def test_wrong_n(self):
        blob = _one()
        self.assert_kept(blob, r"reference_n 2 does not equal n 1", live_sha256=_SOURCE, reference_n=2)

    def test_pin_mismatch(self):
        header, body = _split(_one())
        header["src_sigma"] = "0" * 64
        payload = _frame(header, bytes(body), rehash=True)
        self.assert_kept(payload, "src_sigma does not match the running function", live_sha256=_SOURCE, reference_n=1)

    def test_schema_integer_refused(self):
        header, body = _split(_one())
        header["schema"] = 1
        payload = _frame(header, bytes(body), rehash=True)
        self.assert_kept(payload, "schema is not 2", live_sha256=_SOURCE, reference_n=1)

    def test_schema1_magic_refused(self):
        digest = b"\x00" * 32
        blob = ri_format.encode_index(_SOURCE, False, ["a"], [digest], [4])
        self.assertEqual(blob[:8], b"HRIDX001")
        self.assert_kept(blob, "HRIDX001")
        schema2 = _one()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "schema2.idx"
            path.write_bytes(schema2)
            with self.assertRaisesRegex(contract.ContractError, "bad magic"):
                ri_format.load_index(path, live_sha256=_SOURCE, live_suffix_gz=False, reference_n=1)

    def test_interrupted_short_file(self):
        self.assert_kept(b"HRIDX002", "interrupted short file")
        self.assert_kept(b"short", "interrupted short file")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "short.idx"
            path.write_bytes(b"HRIDX002")
            with self.assertRaisesRegex(contract.ContractError, "interrupted short file"):
                meta_v2.load_schema2(path, live_sha256=_SOURCE, live_suffix_gz=False, reference_n=0)


class Selection(unittest.TestCase):
    def test_select_sets_on_the_same_arrays(self):
        # Length 40 keeps a radius of 32 inside the next record, so only entry 1
        # sees the replacement at index 2. Entry 2 is new. Entries 2 and 3 of
        # the old release are gone.
        old_records = [("a", "a", "A" * 40), ("b", "b", "B" * 40), ("c", "c", "C" * 40), ("d", "d", "D" * 40)]
        new_records = [("a", "a", "A" * 40), ("b", "b", "B" * 40), ("e", "e", "E" * 40)]
        raw = "".join(f">{header}\n{seq}\n" for _ident, header, seq in old_records).encode("utf-8")
        source = hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            built = meta_v2.build_schema2(raw, gzip_suffix=False, out=root / "old.idx", scratch=root / "scratch")
            self.assertEqual(built["n"], 4)
            self.assertEqual(built["source_sha256"], source)
            loaded = meta_v2.load_schema2(
                built["path"], live_sha256=source, live_suffix_gz=False, reference_n=4,
            )
        _ids, old_digests, old_lengths = meta_v2.bind(old_records, "old")
        self.assertEqual(old_digests, [contract.entry_hash(header, seq) for _ident, header, seq in old_records])
        self.assertEqual(loaded.identities, old_digests)
        self.assertEqual(loaded.lengths, old_lengths)
        self.assertEqual(loaded.pos, {digest: i for i, digest in enumerate(old_digests)})
        schema1 = ri_format.ReleaseIndex(
            identities=list(old_digests),
            lengths=list(old_lengths),
            pos={digest: i for i, digest in enumerate(old_digests)},
            source_sha256=source,
            source_suffix_gz=False,
            n=len(old_digests),
        )
        _new_ids, new_digests, new_lengths = meta_v2.bind(new_records, "new")
        self.assertEqual(new_digests, [contract.entry_hash(header, seq) for _ident, header, seq in new_records])
        from_schema1 = ri_format.select_sets(schema1, new_digests, new_lengths)
        from_schema2 = ri_format.select_sets(loaded, new_digests, new_lengths)
        self.assertEqual(from_schema1["delta"], {2})
        self.assertEqual(from_schema1["n_rec"], {1})
        self.assertEqual(from_schema1["removed"], [2, 3])
        self.assertEqual(from_schema2["delta"], from_schema1["delta"])
        self.assertEqual(from_schema2["removed"], from_schema1["removed"])
        self.assertEqual(from_schema2["n_rec"], from_schema1["n_rec"])
        self.assertEqual(from_schema2["sigma_calls"], from_schema1["sigma_calls"])
        schema1_bytes = ri_format.encode_index(source, False, ["a", "b", "c", "d"], old_digests, old_lengths)
        schema2_bytes = meta_v2.encode_schema2(source, False, ["a", "b", "c", "d"], old_digests, old_lengths)
        self.assertEqual(schema1_bytes[:8], b"HRIDX001")
        self.assertEqual(schema2_bytes[:8], b"HRIDX002")
        self.assertNotEqual(schema1_bytes, schema2_bytes)


if __name__ == "__main__":
    unittest.main()

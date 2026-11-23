#!/usr/bin/env python3
"""Convert UniRef50 XML to UniRef FASTA (representative sequences only).

Exploratory. Not S3. Not O1. Not a speed claim.

Streams ``uniref50.xml`` or ``uniref50.xml.gz`` and emits one FASTA record per
``<entry>``, using the representative member sequence, in file order. Headers
follow the UniRef FASTA shape:

    >{entry_id} {name} n={member_count} Tax={tax} TaxID={tax_id} RepID={rep_id}

Sequence lines wrap at 60 characters. The converter is usable for a release
pair only after a byte-identity check against that release's official FASTA.

Usage:
  python3 -I carc/sizing/xml_to_fasta.py --xml PATH --out PATH.fasta
  python3 -I carc/sizing/xml_to_fasta.py --self-check
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SHARED_CHECKOUT = "/scratch1/jjt_373/halo-carc/checkout"
NS = {"u": "http://uniprot.org/uniref"}
WRAP = 60


def is_shared(path: Path | str) -> bool:
    got = os.path.realpath(path)
    shared = os.path.realpath(SHARED_CHECKOUT) if os.path.isdir(SHARED_CHECKOUT) else SHARED_CHECKOUT
    return got == shared or got == SHARED_CHECKOUT or got.startswith(shared.rstrip("/") + "/")


def refuse_shared(path: Path | str) -> None:
    if is_shared(path):
        print("refusing the shared checkout", file=sys.stderr)
        raise SystemExit(2)


def print_clone_provenance(repo_root: Path | None = None) -> None:
    """Emit clone_sha / dirty porcelain for job logs (reported, not gated).

    Slurm freezes the submitted ``.sbatch``; this runs from the ``.py`` at job
    start so a clone HEAD change still appears in the output.
    """
    import subprocess

    root = repo_root or Path(__file__).resolve().parents[2]
    try:
        sha = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        print("clone_sha=unavailable")
        return
    print(f"clone_sha={sha}")
    try:
        porcelain = subprocess.check_output(
            ["git", "-C", str(root), "status", "--porcelain"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.CalledProcessError):
        print("clone_dirty=unavailable")
        return
    dirty = porcelain.strip()
    print(f"clone_dirty={'yes' if dirty else 'no'}")
    if dirty:
        print("clone_diff:")
        print(dirty)


def open_text(path: Path):
    if str(path).endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8", newline="")
    return path.open("rt", encoding="utf-8", newline="")


def local(tag: str) -> str:
    if tag.startswith("{"):
        return tag.rsplit("}", 1)[-1]
    return tag


def fasta_name_from_xml(raw: str) -> str:
    """Map UniRef XML ``<name>`` text to the official FASTA name field.

    Formatting only (no data-dependent branches beyond fixed prefixes):

    1. Strip a leading ``Cluster: `` when present (official FASTA omits it).
    2. Replace each adjacent pair of backslash characters with one backslash
       (XML stores two ``\\`` bytes where the official FASTA has one).
    """

    name = raw.strip()
    if name.startswith("Cluster: "):
        name = name[len("Cluster: ") :]
    name = name.replace("\\\\", "\\")
    return name


def entry_to_record(elem: ET.Element) -> tuple[str, str] | None:
    entry_id = elem.attrib.get("id", "")
    name = ""
    member_count = ""
    tax = ""
    tax_id = ""
    rep_id = ""
    sequence = ""

    for child in elem:
        tag = local(child.tag)
        if tag == "name" and child.text:
            name = fasta_name_from_xml(child.text)
        elif tag == "property":
            ptype = child.attrib.get("type", "")
            value = child.attrib.get("value", "")
            if ptype == "member count":
                member_count = value
            elif ptype == "common taxon":
                tax = value
            elif ptype == "common taxon ID":
                tax_id = value
        elif tag == "representativeMember":
            for grand in child:
                gtag = local(grand.tag)
                if gtag == "dbReference":
                    # Prefer UniProtKB accession / UniParc id as RepID source.
                    rid = grand.attrib.get("id", "")
                    if rid:
                        rep_id = rid
                elif gtag == "sequence" and grand.text:
                    sequence = "".join(grand.text.split())
                elif gtag == "property" and grand.attrib.get("type") == "UniProtKB accession":
                    rep_id = grand.attrib.get("value", rep_id) or rep_id

    if not entry_id or not sequence:
        return None
    if not rep_id:
        # Fall back to the accession-like suffix of the cluster id.
        rep_id = entry_id.split("_", 1)[-1] if "_" in entry_id else entry_id
    header = (
        f"{entry_id} {name} n={member_count} Tax={tax} TaxID={tax_id} RepID={rep_id}"
    )
    return header, sequence


def write_fasta_record(handle, header: str, sequence: str) -> int:
    handle.write(">" + header + "\n")
    for i in range(0, len(sequence), WRAP):
        handle.write(sequence[i : i + WRAP] + "\n")
    return len(sequence)


def convert(xml_path: Path, out_path: Path) -> dict[str, object]:
    refuse_shared(Path(__file__).resolve())
    refuse_shared(xml_path)
    refuse_shared(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".partial")
    n = 0
    letters = 0
    digest = hashlib.sha256()
    with open_text(xml_path) as xml_handle, tmp.open("w", encoding="utf-8", newline="\n") as out:
        for _event, elem in ET.iterparse(xml_handle, events=("end",)):
            if local(elem.tag) != "entry":
                continue
            record = entry_to_record(elem)
            elem.clear()
            if record is None:
                continue
            header, sequence = record
            buf = io.StringIO()
            write_fasta_record(buf, header, sequence)
            chunk = buf.getvalue()
            out.write(chunk)
            digest.update(chunk.encode("utf-8"))
            n += 1
            letters += len(sequence)
            if n % 1_000_000 == 0:
                print(f"converted {n}", file=sys.stderr, flush=True)
    os.replace(tmp, out_path)
    return {
        "records": n,
        "letters": letters,
        "sha256": digest.hexdigest(),
        "out": str(out_path),
    }


def self_check() -> int:
    sample = """<?xml version="1.0"?>
<UniRef xmlns="http://uniprot.org/uniref">
<entry id="UniRef50_P00001" updated="2026-01-01">
  <name>Cluster: Test protein</name>
  <property type="member count" value="2"/>
  <property type="common taxon" value="Homo sapiens"/>
  <property type="common taxon ID" value="9606"/>
  <representativeMember>
    <dbReference type="UniProtKB ID" id="TEST_HUMAN"/>
    <property type="UniProtKB accession" value="P00001"/>
    <sequence length="5" checksum="X">ACDEF</sequence>
  </representativeMember>
</entry>
<entry id="UniRef50_P00002" updated="2026-01-01">
  <name>Already plain</name>
  <property type="member count" value="1"/>
  <property type="common taxon" value="Mus musculus"/>
  <property type="common taxon ID" value="10090"/>
  <representativeMember>
    <dbReference type="UniProtKB ID" id="TEST_MOUSE"/>
    <property type="UniProtKB accession" value="P00002"/>
    <sequence length="3" checksum="Y">GGG</sequence>
  </representativeMember>
</entry>
<entry id="UniRef50_P00003" updated="2026-01-01">
  <name>Cluster: X-element\\\\ORF2 protein (Fragment)</name>
  <property type="member count" value="1"/>
  <property type="common taxon" value="Test sp"/>
  <property type="common taxon ID" value="1"/>
  <representativeMember>
    <dbReference type="UniProtKB ID" id="TEST_X"/>
    <property type="UniProtKB accession" value="P00003"/>
    <sequence length="4" checksum="Z">AAAA</sequence>
  </representativeMember>
</entry>
</UniRef>
"""
    xml_path = Path("/tmp/halo_xml_to_fasta_selfcheck.xml")
    out_path = Path("/tmp/halo_xml_to_fasta_selfcheck.faa")
    xml_path.write_text(sample, encoding="utf-8")
    result = convert(xml_path, out_path)
    body = out_path.read_text(encoding="utf-8")
    expect = (
        ">UniRef50_P00001 Test protein n=2 Tax=Homo sapiens TaxID=9606 RepID=P00001\n"
        "ACDEF\n"
        ">UniRef50_P00002 Already plain n=1 Tax=Mus musculus TaxID=10090 RepID=P00002\n"
        "GGG\n"
        ">UniRef50_P00003 X-element\\ORF2 protein (Fragment) n=1 Tax=Test sp TaxID=1 RepID=P00003\n"
        "AAAA\n"
    )
    if body != expect:
        print("self-check body mismatch", file=sys.stderr)
        print(repr(body), file=sys.stderr)
        return 2
    if result["records"] != 3 or result["letters"] != 12:
        print(f"self-check counts mismatch: {result}", file=sys.stderr)
        return 2
    print("xml_to_fasta: self-check passed")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xml", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)
    print_clone_provenance()
    if args.self_check:
        return self_check()
    if args.xml is None or args.out is None:
        print("usage: xml_to_fasta.py --xml PATH --out PATH | --self-check", file=sys.stderr)
        return 2
    result = convert(args.xml, args.out)
    print(
        f"records={result['records']} letters={result['letters']} "
        f"sha256={result['sha256']} out={result['out']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Read-only cause split of W on E^(8). No DIAMOND search.

Uses the same classifier as carc/real_release/w_breakdown.py and the
maintained selection at radii (48, 36). Exploratory extraction.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 4:
        print("usage: e8_window.py CLONE E0 E1", file=sys.stderr)
        return 2
    clone, e0_path, e1_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    sys.path[:0] = [str(clone), str(clone / "engineering"), str(clone / "nrec")]
    import fast_update as fasta
    import nrec as maintained

    e0 = fasta.read_fasta_fast(e0_path)
    e1 = fasta.read_fasta_fast(e1_path)
    sel = maintained.selection(e0, e1, 48, 36)
    delta, n_rec = set(sel["delta"]), set(sel["n_rec"])
    window = delta | n_rec
    old_by_id = {row[0]: row for row in e0}
    def accession(token: str) -> str:
        return token.split("|")[1] if token.count("|") >= 2 else token
    old_accessions = {accession(row[0]) for row in e0}
    causes = {
        "sequence_changed": 0,
        "header_only": 0,
        "added_renamed_token": 0,
        "added_new_accession": 0,
        "window_only": 0,
    }
    for index in window:
        token, _header, sequence = e1[index]
        if index in n_rec and index not in delta:
            causes["window_only"] += 1
        elif token in old_by_id:
            changed = old_by_id[token][2] != sequence
            causes["sequence_changed" if changed else "header_only"] += 1
        elif accession(token) in old_accessions:
            causes["added_renamed_token"] += 1
        else:
            causes["added_new_accession"] += 1
    pred0 = {row[0]: (e0[i - 1][0] if i else None) for i, row in enumerate(e0)}
    pred1 = {row[0]: (e1[i - 1][0] if i else None) for i, row in enumerate(e1)}
    retained = set(pred0) & set(pred1)
    order_changed = sum(1 for token in retained if pred0[token] != pred1[token])
    out = {
        "label": "exploratory read-only; not a registered S3 result",
        "radii_e": [48, 36],
        "selection": "nrec.selection(e0, e1, 48, 36); W = delta | n_rec",
        "n_E0": len(e0),
        "n_E1": len(e1),
        "abs_removed": len(sel["removed"]),
        "abs_delta": len(delta),
        "abs_n_rec": len(n_rec),
        "abs_W": len(window),
        "causes": causes,
        "retained_records": len(retained),
        "predecessor_differs": order_changed,
        "predecessor_differs_fraction": (order_changed / len(retained)) if retained else None,
        "e0_sha256": hashlib.sha256(e0_path.read_bytes()).hexdigest(),
        "e1_sha256": hashlib.sha256(e1_path.read_bytes()).hexdigest(),
    }
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

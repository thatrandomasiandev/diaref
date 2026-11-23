# Swiss-Prot Q4 fallback (addenda 3–4)

Exploratory. Download only. Do not submit any job that uses this pair until the UniRef XML converter verdict is in.

## Fallback pair (explicit)

**2026_03 → 2026_04** (old → new).

- Old side is our existing reference: \(n=575748\), \(L=209017843\), md5 `bc9d398533e6df582b563c6c03093bd0`.
- New side is current UniProtKB/Swiss-Prot from FTP `current_release/knowledgebase/complete/uniprot_sprot.fasta.gz` (release note: UniProtKB Release **2026_04**, 04-Nov-2026).

| Side | Release | md5 | \(n\) | \(L\) |
|---|---|---|---:|---:|
| old | 2026_03 | `bc9d398533e6df582b563c6c03093bd0` | 575748 | 209017843 |
| new | 2026_04 | `1be1a2a9a44d67f799bac78caa005a10` | 576073 | 209202719 |

Churn vs 2026_03 (accession identity; modified = same accession, different sequence):

| added | removed | modified |
|---:|---:|---:|
| 332 | 7 | 25 |

**Usable: true** (not all counts zero). Artifact: `/scratch1/jjt_373/halo-carc/exploratory/swissprot-fallback-list/PAIR.txt`.

## FTP inventory (addendum 3)

`previous_releases/` present through release-2026_03. Bare `uniprot_sprot.fasta.gz` URLs are 404 there; the file ships inside `uniprot_sprot-only{YYYY_MM}.tar.gz`. 2026_02 also contains that member (not needed once current 2026_04 is the new side).

## Job note

**14455798 → 14455855:** cancelled because it started without a same-release check; 14455855 requires release-note/md5 identity before byte compare.

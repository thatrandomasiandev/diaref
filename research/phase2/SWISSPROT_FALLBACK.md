# Swiss-Prot Q4 fallback inventory (addendum 3)

Exploratory. Download only. Do not submit any job that uses this pair until the UniRef XML converter verdict is in.

## FTP `previous_releases/`

Index: `https://ftp.uniprot.org/pub/databases/uniprot/previous_releases/`

Present through **release-2026_03** (2026_04 is current, not under `previous_releases/`).

Bare paths `knowledgebase/uniprot_sprot.fasta.gz` and `knowledgebase/complete/uniprot_sprot.fasta.gz` return **404** on previous releases. Swiss-Prot FASTA ships inside:

`knowledgebase/uniprot_sprot-only{YYYY_MM}.tar.gz` as member `uniprot_sprot.fasta.gz`.

## Chosen prior

**2026_03** — newest previous release whose sprot-only tar contains `uniprot_sprot.fasta.gz`.

Download target (CARC):

`/scratch1/jjt_373/halo-carc/exploratory/swissprot-fallback-list/uniprot_sprot_2026_03.fasta.gz`

Listing artifact: `…/swissprot-fallback-list/LISTING.txt`.

## Pair note

A Swiss-Prot-scale Q4 pair still needs a second, older release (e.g. 2026_02, which also ships the same tar layout). That older file is **not** downloaded in this addendum; only the chosen latest prior is. Nothing that uses this download is submitted until the converter verdict lands.

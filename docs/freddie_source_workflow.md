# Freddie Mac source verification

The study uses three Standard samples from the Freddie Mac Single-Family Loan-Level Dataset. Each archive pairs a mortgage origination file with monthly performance records. The [acquisition manifest](freddie_source_manifest.json) records archive names, sizes, SHA-256 fingerprints, expected members and the source release. The [access record](data_access.json) documents the original acquisition. The later [research protocol](research_protocol_2026-11-27.md) fixes the vintage assignments and study design.

## Public check

Run the metadata check without access to the loan records.

```sh
python -m resl.freddie_source --metadata-only --out results/source-metadata.json
```

The source workflow tests file-integrity failures using invented archives. It also checks that the intentionally incomplete [example review](hazim_review.example.json) blocks training, even when data access is recorded. This check does not evaluate the separate private review used in the completed study.

## Local archive check

Researchers with their own permitted access can obtain the archives through the [Clarity portal](https://claritydownload.fmapps.freddiemac.com/CRT/#/sflld). Review the [dataset terms](https://capitalmarkets.freddiemac.com/crt/docs/pdfs/fre_terms_conditions_sflld.pdf) before using the records. Keep the matching original ZIPs in the ignored local directory below.

```sh
python -m resl.freddie_source --archive-dir data/raw/freddie_mac/2026-11-07 --out results/source-local.json
```

The check verifies archive sizes, fingerprints, member names and CRCs. A different release may have different fingerprints. The [source and evaluation review](research_review_2026-11-27.md) documents how the selected release maps to the study fields, calendar and outcome.

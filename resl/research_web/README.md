# Real-data research workspace

Static browser interface for the frozen November 27 academic study. The application uses fictional inputs and exposes aggregate held-out results, model limitations and missing-value handling.

Build with `python -m resl.build_research_site --model-dir models/d3_2026-11-27 --cohort-dir data/processed/d3_2026-11-27 --out agent_work/research-site`. The builder selects ten explicit public files, verifies the frozen model/test evidence and versions imported assets. It never copies private directories.

The original synthetic demonstration remains separately available in `resl/demo_web/`; its provenance guards remain intact. The real-data package is for noncommercial academic research and is not a reliable individual default-probability or lending-decision service.

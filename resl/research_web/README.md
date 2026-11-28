# Real-data research workspace

Responsive browser experience for the frozen November 27 academic study, with a black-and-gold overview, interactive architectural sculpture and a separate assessment workspace. The application uses fictional inputs and exposes aggregate held-out results, model limitations and missing-value handling.

Build with `python -m resl.build_research_site --model-dir models/d3_2026-11-27 --cohort-dir data/processed/d3_2026-11-27 --out agent_work/research-site`. The builder selects ten explicit public files, verifies the frozen model/test evidence and versions imported assets. It never copies private directories.

The original synthetic demonstration remains separately available in `resl/demo_web/`; its provenance guards remain intact. The real-data package is for noncommercial academic research and is not a reliable individual default-probability or lending-decision service.

The decorative sculpture is built from procedural 3D geometry. WebGL is preferred; a depth-buffered Canvas renderer keeps rotation and animation working when WebGL is unavailable. It has no external library or network dependency. Drag or left/right keys rotate the scene; Pause motion and the operating-system reduced-motion preference stop automatic motion. Rendering sleeps when the scene or browser tab is hidden; the software renderer is limited to about 30 frames per second. A static CSS fallback remains for devices without either canvas context. The sculpture has no relationship to risk estimates.

Navigation supports direct hashes, browser history, mobile menu controls and keyboard focus. Scroll reveals, chart drawing, hover states and result feedback provide motion without changing the frozen research calculations.

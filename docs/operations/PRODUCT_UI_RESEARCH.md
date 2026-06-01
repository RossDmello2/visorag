# Product UI Research

No hosted UI is included in the first clean release.

Reasoning:

- The authoritative notebook exposes a local FastAPI API, not a stable browser UI.
- Adding a new web UI would be a product expansion and a larger testing surface.
- The contribution goal is best served by a clean package, API, CLI, and documentation first.

Future UI options:

- Minimal local upload/query page for API demos.
- Streamlit or Gradio demo regenerated from the package, not from stale original files.
- Hosted demo only after API auth, CORS, document privacy, and GPU runtime costs are resolved.

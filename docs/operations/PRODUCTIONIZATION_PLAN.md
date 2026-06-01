# Productionization Plan

## Goals

- Build a clean repository from the authoritative notebook only.
- Preserve current notebook behavior and response contracts.
- Add import-safe Python package extraction.
- Add GitHub community and security files.
- Add static and mocked tests that do not require GPU hardware in CI.

## Verification Gates

- Notebook JSON and code-cell AST parse.
- Package import smoke without model loading.
- Unit tests for validation, extraction parsing, API auth, and error handling.
- Ruff lint and format check.
- Root excludes stale derived files.

## Deferred Work

- Optional self-hosted GPU workflow.
- Public demo video or screenshots.
- Controlled notebook filename cleanup after release.

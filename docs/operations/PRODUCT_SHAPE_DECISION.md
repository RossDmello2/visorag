# Product Shape Decision

Decision: notebook plus package.

The notebook remains provenance and runtime authority. The package makes the project maintainable for GitHub contributors, tests, CLI use, and API serving without requiring contributors to edit notebook cells for every structural change.

Rejected options:

- Notebook-only: too hard for professional contribution workflows and CI.
- API-only: would erase notebook provenance and risk changing behavior without a stable reference.

Implementation default:

- Keep the exact notebook filename for zero disruption.
- Exclude stale sibling files from the clean repo.
- Make `src/visorag/features/` the future extension point.

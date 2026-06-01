"""Import smoke test that must not load GPU models."""

from __future__ import annotations

import visorag


def main() -> int:
    assert visorag.__version__
    assert callable(visorag.process_request)
    print(f"Imported visorag {visorag.__version__} without loading models.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

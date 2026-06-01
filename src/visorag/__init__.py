"""VisoRAG package.

The package is intentionally import-safe: importing ``visorag`` does not load
GPU models, allocate CUDA memory, or start FastAPI. Runtime components are lazy.
"""

from .config import Config
from .pipeline import process_request

__all__ = ["Config", "process_request"]
__version__ = "0.1.0"

"""Command-line interface for VisoRAG."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import httpx
import uvicorn

from visorag.api.app import create_app
from visorag.config import Config, get_config


def _cmd_serve(args: argparse.Namespace) -> int:
    settings = get_config()
    config = Config(
        api_host=args.host or settings.api_host, api_port=args.port or settings.api_port
    )
    uvicorn.run(create_app(config), host=config.api_host, port=config.api_port, log_level="info")
    return 0


def _cmd_health(args: argparse.Namespace) -> int:
    response = httpx.get(f"{args.url.rstrip('/')}/health", timeout=30)
    print(json.dumps(response.json(), indent=2))
    return 0 if response.is_success else 1


def _cmd_query(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.exists():
        raise SystemExit(f"File not found: {path}")
    headers = {"Authorization": f"Bearer {args.token}"}
    data = {
        "query": args.query,
        "query_type": args.query_type,
        "document_type": args.document_type or path.suffix.lstrip(".").lower(),
        "top_k": str(args.top_k),
    }
    with path.open("rb") as file_obj:
        files = {"file": (path.name, file_obj)}
        response = httpx.post(
            f"{args.url.rstrip('/')}/query",
            headers=headers,
            files=files,
            data=data,
            timeout=args.timeout,
        )
    print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    return 0 if response.is_success else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="visorag", description="Vision-first document RAG.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    serve = subparsers.add_parser("serve", help="Start the local FastAPI server.")
    serve.add_argument("--host", default=None)
    serve.add_argument("--port", type=int, default=None)
    serve.set_defaults(func=_cmd_serve)

    health = subparsers.add_parser("health", help="Call the API health endpoint.")
    health.add_argument("--url", default="http://127.0.0.1:8000")
    health.set_defaults(func=_cmd_health)

    query = subparsers.add_parser("query", help="Submit a file and query to the API.")
    query.add_argument("--url", default="http://127.0.0.1:8000")
    query.add_argument("--token", required=True)
    query.add_argument("--file", required=True)
    query.add_argument("--query", required=True)
    query.add_argument(
        "--query-type", choices=["factual", "summary", "extraction"], default="factual"
    )
    query.add_argument("--document-type", default=None)
    query.add_argument("--top-k", type=int, default=5)
    query.add_argument("--timeout", type=float, default=180.0)
    query.set_defaults(func=_cmd_query)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

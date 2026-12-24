#!/usr/bin/env python3
"""Thin Vertex AI client（本庫｜憑證只讀 OUT 內 ops/secrets/vertex）。

對齊 flash 的 google-genai + Google Search grounding，但**禁**讀工作區外路徑。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai.types import (
    GenerateContentConfig,
    GoogleSearch,
    HttpOptions,
    Tool,
)

_PKG = Path(__file__).resolve().parent
_OUT = _PKG.parents[2]
_SECRETS_DIR = _OUT / "ops" / "secrets" / "vertex"


def out_root() -> Path:
    override = (os.environ.get("OUT_ROOT") or "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return _OUT.resolve()


def vertex_secrets_dir() -> Path:
    """只許 OUT 內；VERTEX_SECRETS_DIR 若設也必須落在 OUT 下。"""
    root = out_root()
    override = (os.environ.get("VERTEX_SECRETS_DIR") or "").strip()
    if override:
        path = Path(override).expanduser().resolve()
        try:
            path.relative_to(root)
        except ValueError:
            sys.exit(
                f"VERTEX_SECRETS_DIR must be inside OUT ({root}); got {path}"
            )
        return path
    return (root / "ops" / "secrets" / "vertex").resolve()


def load_vertex_config() -> dict[str, str]:
    root = out_root()
    base = vertex_secrets_dir()
    env_override = (os.environ.get("VERTEX_ENV_FILE") or "").strip()
    if env_override:
        path = Path(env_override).expanduser().resolve()
        try:
            path.relative_to(root)
        except ValueError:
            sys.exit(f"VERTEX_ENV_FILE must be inside OUT ({root}); got {path}")
        if not path.is_file():
            sys.exit(f"VERTEX_ENV_FILE not found: {path}")
        load_dotenv(path, override=False)
        base = path.parent
    else:
        path = base / ".env"
        if not path.is_file():
            sys.exit(
                "Missing Vertex env. Put credentials in-workspace:\n"
                "  ops/secrets/vertex/.env\n"
                "  ops/secrets/vertex/sa.json\n"
                "See ops/secrets/vertex/.env.example"
            )
        load_dotenv(path, override=False)

    project = os.getenv("GOOGLE_CLOUD_PROJECT", "").strip()
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "global").strip()
    model = os.getenv("VERTEX_MODEL", "gemini-3.5-flash").strip()
    use_enterprise = os.getenv("GOOGLE_GENAI_USE_ENTERPRISE", "True").strip()

    if not project:
        sys.exit("Missing GOOGLE_CLOUD_PROJECT in ops/secrets/vertex/.env")

    os.environ["GOOGLE_GENAI_USE_ENTERPRISE"] = use_enterprise
    os.environ.setdefault("GOOGLE_CLOUD_PROJECT", project)
    os.environ.setdefault("GOOGLE_CLOUD_LOCATION", location)

    creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
    if not creds:
        default_sa = base / "sa.json"
        if default_sa.is_file():
            creds = str(default_sa)
    if creds:
        cred_path = Path(creds).expanduser()
        if not cred_path.is_absolute():
            cred_path = (base / cred_path).resolve()
        else:
            cred_path = cred_path.resolve()
        try:
            cred_path.relative_to(root)
        except ValueError:
            sys.exit(
                f"Credentials must be inside OUT ({root}); got {cred_path}"
            )
        if not cred_path.is_file():
            sys.exit(f"Credentials file not found: {cred_path}")
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(cred_path)

    return {
        "project": project,
        "location": location,
        "model": model,
        "base": str(base),
        "env_file": str(path),
    }


def extract_citations(response) -> list[dict]:
    citations: list[dict] = []
    meta = getattr(response, "candidates", None) or []
    if not meta:
        return citations
    grounding = getattr(meta[0], "grounding_metadata", None)
    if not grounding:
        return citations
    chunks = getattr(grounding, "grounding_chunks", None) or []
    for chunk in chunks:
        web = getattr(chunk, "web", None)
        if not web:
            continue
        citations.append(
            {
                "title": getattr(web, "title", None),
                "uri": getattr(web, "uri", None),
            }
        )
    return citations


def generate_with_search(
    prompt: str,
    *,
    model: str | None = None,
    temperature: float = 0.4,
) -> dict:
    cfg = load_vertex_config()
    use_model = (model or cfg["model"]).strip()
    client = genai.Client(http_options=HttpOptions(api_version="v1"))
    response = client.models.generate_content(
        model=use_model,
        contents=prompt,
        config=GenerateContentConfig(
            temperature=temperature,
            tools=[Tool(google_search=GoogleSearch())],
        ),
    )
    return {
        "model": use_model,
        "project": cfg["project"],
        "location": cfg["location"],
        "answer": response.text,
        "citations": extract_citations(response),
    }

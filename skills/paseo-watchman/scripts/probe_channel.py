#!/usr/bin/env python3
"""Minimal health probe for a Paseo model provider channel.

Reads provider endpoint and API key directly from ~/.paseo/config.json (or a custom path)
and sends a tiny completion request to verify channel availability.
Never prints API keys, Authorization headers, or raw config secrets.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_CONFIG_PATH = Path.home() / ".paseo" / "config.json"
DEFAULT_TIMEOUT = 20
DEFAULT_ANTHROPIC_VERSION = "2023-06-01"
MAX_ERROR_CHARS = 300


def _load_provider_env(config_path: Path, provider_name: str) -> dict[str, str]:
    if not config_path.is_file():
        raise FileNotFoundError(f"Paseo config not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    providers = cfg.get("agents", {}).get("providers", {})
    if provider_name not in providers:
        available = sorted(providers.keys())
        raise KeyError(f"Provider '{provider_name}' not found. Available: {available}")
    raw_env = providers[provider_name].get("env") or {}
    return {str(k): str(v) for k, v in raw_env.items() if v is not None}


def _find_env(env: dict[str, str], exact_keys: tuple[str, ...], suffixes: tuple[str, ...]) -> str:
    for key in exact_keys:
        if env.get(key):
            return env[key].strip()
    for key, val in env.items():
        if val and any(key.endswith(sfx) for sfx in suffixes):
            return val.strip()
    return ""


def _detect_protocol(env: dict[str, str], requested: str) -> str:
    if requested in ("anthropic", "openai"):
        return requested
    if _find_env(env, ("ANTHROPIC_BASE_URL",), ("_ANTHROPIC_BASE_URL",)):
        return "anthropic"
    if _find_env(env, ("OPENAI_BASE_URL",), ("_OPENAI_BASE_URL",)):
        return "openai"
    if _find_env(env, ("ANTHROPIC_API_KEY",), ("_ANTHROPIC_API_KEY",)):
        return "anthropic"
    if _find_env(env, ("OPENAI_API_KEY",), ("_OPENAI_API_KEY",)):
        return "openai"
    raise ValueError(
        "Unable to infer protocol from provider env; pass --protocol anthropic|openai "
        "and optionally --base-url / --api-key-env."
    )


def _resolve_endpoint_and_key(
    env: dict[str, str],
    protocol: str,
    base_url_override: str | None,
    api_key_env: str | None,
) -> tuple[str, str]:
    if protocol == "anthropic":
        base_url = base_url_override or _find_env(
            env,
            ("ANTHROPIC_BASE_URL",),
            ("_ANTHROPIC_BASE_URL", "_BASE_URL"),
        )
        api_key = (
            (env.get(api_key_env) or os.environ.get(api_key_env or "", ""))
            if api_key_env
            else _find_env(env, ("ANTHROPIC_API_KEY",), ("_ANTHROPIC_API_KEY", "_API_KEY"))
        )
        if not base_url:
            raise ValueError("Missing base URL for anthropic provider")
        base_url = base_url.rstrip("/")
        url = base_url if base_url.endswith("/v1/messages") else f"{base_url}/v1/messages"
    else:
        base_url = base_url_override or _find_env(
            env,
            ("OPENAI_BASE_URL",),
            ("_OPENAI_BASE_URL", "_BASE_URL"),
        )
        api_key = (
            (env.get(api_key_env) or os.environ.get(api_key_env or "", ""))
            if api_key_env
            else _find_env(env, ("OPENAI_API_KEY",), ("_OPENAI_API_KEY", "_API_KEY"))
        )
        if not base_url:
            raise ValueError("Missing base URL for openai provider")
        base_url = base_url.rstrip("/")
        if base_url.endswith("/chat/completions"):
            url = base_url
        elif base_url.endswith("/v1"):
            url = f"{base_url}/chat/completions"
        else:
            url = f"{base_url}/v1/chat/completions"

    if not api_key:
        raise ValueError(f"Missing API key for {protocol} provider")
    return url, api_key.strip()


def _build_request(url: str, api_key: str, protocol: str, model: str) -> urllib.request.Request:
    payload = {
        "model": model,
        "max_tokens": 5,
        "messages": [{"role": "user", "content": "hi"}],
    }
    headers = {"Content-Type": "application/json"}
    if protocol == "anthropic":
        headers["x-api-key"] = api_key
        headers["anthropic-version"] = DEFAULT_ANTHROPIC_VERSION
    else:
        headers["Authorization"] = f"Bearer {api_key}"

    return urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )


def _sanitize_error(body: str, secret: str) -> str:
    text = body.strip().replace("\r", " ").replace("\n", " ")
    if secret:
        text = text.replace(secret, "[REDACTED]")
    if len(text) > MAX_ERROR_CHARS:
        text = text[:MAX_ERROR_CHARS] + "..."
    return text


def probe(
    config_path: Path,
    provider_name: str,
    model: str,
    protocol_arg: str,
    base_url_override: str | None,
    api_key_env: str | None,
    timeout: int,
) -> tuple[int, dict[str, Any]]:
    env = _load_provider_env(config_path, provider_name)
    protocol = _detect_protocol(env, protocol_arg)
    url, api_key = _resolve_endpoint_and_key(env, protocol, base_url_override, api_key_env)
    req = _build_request(url, api_key, protocol, model)

    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", resp.getcode())
            resp.read(256)
            elapsed_ms = int((time.monotonic() - started) * 1000)
            ok = status == 200
            return (0 if ok else 1), {
                "ok": ok,
                "provider": provider_name,
                "model": model,
                "protocol": protocol,
                "http_status": status,
                "latency_ms": elapsed_ms,
                "error_summary": None if ok else f"Unexpected HTTP status {status}",
            }
    except urllib.error.HTTPError as exc:
        elapsed_ms = int((time.monotonic() - started) * 1000)
        raw_body = ""
        try:
            raw_body = exc.read(1024).decode("utf-8", errors="replace")
        except OSError:
            raw_body = str(exc)
        return 1, {
            "ok": False,
            "provider": provider_name,
            "model": model,
            "protocol": protocol,
            "http_status": exc.code,
            "latency_ms": elapsed_ms,
            "error_summary": _sanitize_error(raw_body or str(exc), api_key),
        }
    except OSError as exc:
        elapsed_ms = int((time.monotonic() - started) * 1000)
        return 2, {
            "ok": False,
            "provider": provider_name,
            "model": model,
            "protocol": protocol,
            "http_status": None,
            "latency_ms": elapsed_ms,
            "error_summary": _sanitize_error(str(exc), api_key),
        }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Probe a Paseo provider/model channel without exposing secrets."
    )
    parser.add_argument("--provider", required=True, help="Provider key in ~/.paseo/config.json")
    parser.add_argument("--model", required=True, help="Model name to probe")
    parser.add_argument(
        "--protocol",
        choices=("auto", "anthropic", "openai"),
        default="auto",
        help="API protocol (default: auto-detect from provider env)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help=f"Path to Paseo config.json (default: {DEFAULT_CONFIG_PATH})",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Optional base URL override (if not set in provider env)",
    )
    parser.add_argument(
        "--api-key-env",
        default=None,
        help="Optional env var name for API key lookup",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"HTTP timeout in seconds (default: {DEFAULT_TIMEOUT})",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    try:
        code, result = probe(
            config_path=args.config,
            provider_name=args.provider,
            model=args.model,
            protocol_arg=args.protocol,
            base_url_override=args.base_url,
            api_key_env=args.api_key_env,
            timeout=args.timeout,
        )
    except (FileNotFoundError, KeyError, ValueError) as exc:
        result = {
            "ok": False,
            "provider": args.provider,
            "model": args.model,
            "protocol": args.protocol,
            "http_status": None,
            "latency_ms": 0,
            "error_summary": str(exc),
        }
        code = 3
    sys.stdout.write(json.dumps(result, ensure_ascii=False) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

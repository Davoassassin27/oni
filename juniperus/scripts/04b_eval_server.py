#!/usr/bin/env python
"""Paso 4b: evaluar un GGUF contra ``llama-server`` por HTTP.

Sirve para máquinas donde el wheel de ``llama-cpp-python`` no corre (por
ejemplo Windows sin AVX-512). Arranca ``llama-server`` con el GGUF, espera
``/health`` y usa el endpoint OpenAI-compatible. También acepta un servidor ya
levantado con ``--server-url``.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from _bootstrap import setup

setup()

from juniperus.dataset import load_records  # noqa: E402
from juniperus.evaluate import evaluate, write_report  # noqa: E402
from juniperus.prompts import build_messages  # noqa: E402
from juniperus.runtime import (  # noqa: E402
    IntentParseError,
    RouteBackendError,
    RouteMeta,
    RouteResult,
    parse_decision,
)
from schema.intent_schema import Intent, LoopStatus, RouterContext, RouterIntent  # noqa: E402

DEFAULT_SERVER = Path("third_party/llama-bin/extracted/llama-server.exe")


class HttpLlamaBackend:
    name = "llama-server"

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")[:400]
            raise RouteBackendError(f"HTTP {error.code}: {body}") from error
        except urllib.error.URLError as error:
            raise RouteBackendError(f"server unreachable: {error.reason}") from error

    def route(
        self,
        text: str,
        context: RouterContext | dict[str, Any] | None = None,
        gold: RouterIntent | dict[str, Any] | None = None,
    ) -> RouteResult:
        started = time.perf_counter()
        messages = build_messages(text, context)
        raw = ""
        error: str | None = None
        usage: dict[str, Any] = {}

        for attempt in range(2):
            payload: dict[str, Any] = {
                "messages": messages,
                "temperature": 0.0,
                "max_tokens": 256,
                "stop": ["\n\nUSER", "\n\nPEDIDO"],
                "stream": False,
            }
            try:
                response = self._post({**payload, "response_format": {"type": "json_object"}})
            except RouteBackendError:
                response = self._post(payload)

            raw = (response["choices"][0]["message"]["content"] or "").strip()
            usage = response.get("usage") or {}
            try:
                decision = parse_decision(raw)
                return RouteResult(
                    decision=decision,
                    meta=RouteMeta(
                        backend=self.name,
                        model=self.model,
                        latency_ms=(time.perf_counter() - started) * 1000,
                        retries=attempt,
                        prompt_tokens=usage.get("prompt_tokens"),
                        completion_tokens=usage.get("completion_tokens"),
                    ),
                    raw=raw,
                )
            except IntentParseError as parse_error:
                error = str(parse_error)
                messages = [
                    *messages,
                    {"role": "assistant", "content": raw[:1200]},
                    {
                        "role": "user",
                        "content": "Tu salida anterior no era un objeto JSON válido. "
                        "Respondé SOLO el objeto JSON del contrato, sin markdown.",
                    },
                ]

        return RouteResult(
            decision=RouterIntent(
                intent=Intent.UNKNOWN,
                loop_status=LoopStatus.NEEDS_HUMAN,
                max_iterations=1,
                reasoning="El modelo no produjo una decisión válida.",
            ),
            meta=RouteMeta(
                backend=self.name,
                model=self.model,
                latency_ms=(time.perf_counter() - started) * 1000,
                retries=1,
                degraded=True,
                error=error,
            ),
            raw=raw,
        )


def wait_for_health(url: str, timeout: float = 90.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=2) as response:
                if response.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise TimeoutError(f"llama-server did not become healthy at {url}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate a GGUF through llama-server")
    parser.add_argument("--dataset", type=Path, default=Path("data/processed/test.jsonl"))
    parser.add_argument("--model-path", type=Path, default=Path("models/juniperus-v1.Q4_K_M.gguf"))
    parser.add_argument("--server-url", default=None, help="use an already running server")
    parser.add_argument("--server-exe", type=Path, default=DEFAULT_SERVER)
    parser.add_argument("--port", type=int, default=7768)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--out", type=Path, default=Path("reports/llama"))
    args = parser.parse_args(argv)

    process: subprocess.Popen[bytes] | None = None
    if args.server_url:
        url = args.server_url
    else:
        if not args.server_exe.is_file():
            raise FileNotFoundError(f"llama-server not found: {args.server_exe}")
        if not args.model_path.is_file():
            raise FileNotFoundError(f"GGUF not found: {args.model_path}")
        url = f"http://127.0.0.1:{args.port}"
        log_path = args.model_path.with_suffix(".server.log")
        log = log_path.open("wb")
        process = subprocess.Popen(
            [
                str(args.server_exe),
                "-m",
                str(args.model_path),
                "--host",
                "127.0.0.1",
                "--port",
                str(args.port),
                "-c",
                "2048",
                "-t",
                str(args.threads),
                "--jinja",
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            wait_for_health(url)
            backend = HttpLlamaBackend(url, str(args.model_path))
            records = load_records(args.dataset)
            report = evaluate(records, backend, limit=args.limit)
            json_path, md_path = write_report(report, args.out)
            metrics = report["metrics"]
            print(
                f"{report['examples']} examples - {report['backend']} - "
                f"intent {metrics['intent_accuracy']:.1%} - exact {metrics['exact_match']:.1%} - "
                f"schema {metrics['schema_ok']:.1%} - p95 {report['latency_ms']['p95']} ms"
            )
            print(f"report: {json_path}")
            print(f"report: {md_path}")
            print(f"server log: {log_path}")
            return 0
        finally:
            if process and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
            log.close()

    backend = HttpLlamaBackend(url, args.server_url)
    records = load_records(args.dataset)
    report = evaluate(records, backend, limit=args.limit)
    json_path, md_path = write_report(report, args.out)
    print(f"report: {json_path}")
    print(f"report: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

"""Carga simples (stdlib): gera tráfego e resume p50/p95 e taxa de erro.

Uso: python3 scripts/load.py [--url http://localhost:8080] [--requests 200]
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
import urllib.error
import urllib.request


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round(pct / 100 * (len(ordered) - 1))))
    return ordered[index]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8080")
    parser.add_argument("--requests", type=int, default=200)
    args = parser.parse_args()

    latencies_ms: list[float] = []
    errors = 0
    for i in range(args.requests):
        req = urllib.request.Request(
            f"{args.url}/orders",
            data=json.dumps({"item": "item-ficticio", "quantidade": 1}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        started = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                resp.read()
                if resp.status >= 500:
                    errors += 1
        except urllib.error.HTTPError as exc:
            if exc.code >= 500:
                errors += 1
        except OSError:
            errors += 1
        latencies_ms.append((time.perf_counter() - started) * 1000)

    print(f"requisicoes: {args.requests}")
    print(f"erros: {errors} ({errors / args.requests:.1%})")
    print(f"latencia media: {statistics.mean(latencies_ms):.1f} ms")
    print(f"latencia p50: {percentile(latencies_ms, 50):.1f} ms")
    print(f"latencia p95: {percentile(latencies_ms, 95):.1f} ms")


if __name__ == "__main__":
    main()

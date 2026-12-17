"""Serviço simulado de pedidos para o lab de observabilidade.

Somente biblioteca padrão do Python 3.12. Dados 100% fictícios.
Latência e erro são configuráveis por variáveis de ambiente para
exercitar métricas, logs, SLO e alertas sem depender de nuvem.
"""

from __future__ import annotations

import json
import os
import random
import threading
import time
import uuid
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


@dataclass
class Config:
    port: int = 8080
    base_latency_ms: float = 20.0
    jitter_ms: float = 30.0
    error_rate: float = 0.02  # 2% de erros simulados

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            port=int(os.getenv("PORT", "8080")),
            base_latency_ms=float(os.getenv("BASE_LATENCY_MS", "20")),
            jitter_ms=float(os.getenv("JITTER_MS", "30")),
            error_rate=float(os.getenv("ERROR_RATE", "0.02")),
        )


@dataclass
class Metrics:
    """Métricas em memória, expostas em formato texto estilo Prometheus."""

    requests_total: Counter = field(default_factory=Counter)  # (endpoint, status)
    latency_sum_s: defaultdict = field(default_factory=lambda: defaultdict(float))
    latency_count: Counter = field(default_factory=Counter)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def observe(self, endpoint: str, status: int, latency_s: float) -> None:
        with self._lock:
            self.requests_total[(endpoint, str(status))] += 1
            self.latency_sum_s[endpoint] += latency_s
            self.latency_count[endpoint] += 1

    def render_prometheus(self) -> str:
        lines = [
            "# HELP http_requests_total Total de requisicoes HTTP.",
            "# TYPE http_requests_total counter",
        ]
        with self._lock:
            for (endpoint, status), value in sorted(self.requests_total.items()):
                lines.append(
                    f'http_requests_total{{endpoint="{endpoint}",status="{status}"}} {value}'
                )
            lines += [
                "# HELP http_request_duration_seconds_sum Soma das latencias.",
                "# TYPE http_request_duration_seconds_sum counter",
            ]
            for endpoint, value in sorted(self.latency_sum_s.items()):
                lines.append(
                    f'http_request_duration_seconds_sum{{endpoint="{endpoint}"}} {value:.6f}'
                )
            lines += [
                "# HELP http_request_duration_seconds_count Requisicoes medidas.",
                "# TYPE http_request_duration_seconds_count counter",
            ]
            for endpoint, value in sorted(self.latency_count.items()):
                lines.append(
                    f'http_request_duration_seconds_count{{endpoint="{endpoint}"}} {value}'
                )
        return "\n".join(lines) + "\n"


def log_json(level: str, message: str, **fields: object) -> None:
    record = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "level": level,
        "message": message,
        **fields,
    }
    print(json.dumps(record, ensure_ascii=False), flush=True)


class OrdersService:
    """Lógica simulada, separada do transporte para ser testável."""

    def __init__(self, config: Config, rng: random.Random | None = None) -> None:
        self.config = config
        self.metrics = Metrics()
        self._rng = rng or random.Random()
        self._orders: list[dict] = []

    def health(self) -> tuple[int, dict]:
        return 200, {"status": "ok"}

    def create_order(self, payload: dict) -> tuple[int, dict]:
        latency_ms = self.config.base_latency_ms + self._rng.uniform(
            0, self.config.jitter_ms
        )
        time.sleep(latency_ms / 1000)
        if self._rng.random() < self.config.error_rate:
            return 500, {"error": "erro simulado de processamento"}
        order = {
            "id": str(uuid.uuid4()),
            "item": payload.get("item", "item-ficticio"),
            "quantidade": payload.get("quantidade", 1),
            "status": "confirmado",
        }
        self._orders.append(order)
        return 201, order


def make_handler(service: OrdersService) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args: object) -> None:  # silencia log padrão
            pass

        def _handle(self, method: str) -> None:
            request_id = self.headers.get("X-Request-Id") or str(uuid.uuid4())
            started = time.perf_counter()
            endpoint = self.path.split("?")[0]
            status, body, content_type = 404, {"error": "rota nao encontrada"}, "application/json"

            if method == "GET" and endpoint == "/health":
                status, body = service.health()
            elif method == "GET" and endpoint == "/metrics":
                status, body, content_type = (
                    200,
                    service.metrics.render_prometheus(),
                    "text/plain; version=0.0.4",
                )
            elif method == "POST" and endpoint == "/orders":
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b"{}"
                try:
                    payload = json.loads(raw or b"{}")
                except json.JSONDecodeError:
                    status, body = 400, {"error": "json invalido"}
                else:
                    status, body = service.create_order(payload)

            latency_s = time.perf_counter() - started
            service.metrics.observe(endpoint, status, latency_s)
            log_json(
                "error" if status >= 500 else "info",
                "http_request",
                request_id=request_id,
                method=method,
                endpoint=endpoint,
                status=status,
                latency_ms=round(latency_s * 1000, 2),
            )
            data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("X-Request-Id", request_id)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            self._handle("GET")

        def do_POST(self) -> None:
            self._handle("POST")

    return Handler


def main() -> None:
    config = Config.from_env()
    service = OrdersService(config)
    server = ThreadingHTTPServer(("0.0.0.0", config.port), make_handler(service))
    log_json("info", "service_started", port=config.port)
    server.serve_forever()


if __name__ == "__main__":
    main()

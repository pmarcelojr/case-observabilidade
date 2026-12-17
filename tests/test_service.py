import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.service import Config, Metrics, OrdersService


def service(error_rate=0.0, base_latency_ms=0.0, jitter_ms=0.0):
    config = Config(
        base_latency_ms=base_latency_ms, jitter_ms=jitter_ms, error_rate=error_rate
    )
    return OrdersService(config, rng=random.Random(42))


class HealthTest(unittest.TestCase):
    def test_health_ok(self):
        status, body = service().health()
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")


class OrdersTest(unittest.TestCase):
    def test_create_order_success(self):
        status, body = service().create_order({"item": "livro", "quantidade": 2})
        self.assertEqual(status, 201)
        self.assertEqual(body["status"], "confirmado")

    def test_error_rate_one_always_fails(self):
        status, _ = service(error_rate=1.0).create_order({})
        self.assertEqual(status, 500)

    def test_error_rate_zero_never_fails(self):
        svc = service(error_rate=0.0)
        for _ in range(20):
            status, _ = svc.create_order({})
            self.assertEqual(status, 201)


class MetricsTest(unittest.TestCase):
    def test_render_prometheus_counts_requests(self):
        metrics = Metrics()
        metrics.observe("/orders", 201, 0.05)
        metrics.observe("/orders", 500, 0.10)
        text = metrics.render_prometheus()
        self.assertIn('http_requests_total{endpoint="/orders",status="201"} 1', text)
        self.assertIn('http_requests_total{endpoint="/orders",status="500"} 1', text)
        self.assertIn('http_request_duration_seconds_count{endpoint="/orders"} 2', text)


if __name__ == "__main__":
    unittest.main()

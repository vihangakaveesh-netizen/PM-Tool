import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.middleware import SlidingWindowRateLimiter, render_prometheus_metrics


class ObservabilityTests(unittest.TestCase):
    def test_rate_limiter_blocks_after_limit(self) -> None:
        limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=60)
        self.assertTrue(limiter.allow("1.2.3.4", now=100.0)[0])
        self.assertTrue(limiter.allow("1.2.3.4", now=101.0)[0])
        self.assertTrue(limiter.allow("1.2.3.4", now=102.0)[0])
        allowed, retry_after = limiter.allow("1.2.3.4", now=103.0)
        self.assertFalse(allowed)
        self.assertGreaterEqual(retry_after, 1)
        self.assertTrue(limiter.allow("1.2.3.4", now=161.0)[0])

    def test_prometheus_metrics_format(self) -> None:
        text = render_prometheus_metrics()
        self.assertIn("# TYPE pm_tool_http_requests_total counter", text)
        self.assertIn("# TYPE pm_tool_http_request_latency_ms_avg gauge", text)


if __name__ == "__main__":
    unittest.main()

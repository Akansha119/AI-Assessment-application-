#!/usr/bin/env python3
"""Small concurrency benchmark for the AssessIQ read API.

Example:
    python scripts/benchmark_api.py --base-url http://localhost:8000 \
        --email demo@example.com --password DemoPass123 --requests 200 --concurrency 20
"""
from __future__ import annotations

import argparse
import asyncio
import statistics
import time

import httpx

DEFAULT_PATHS = [
    "/api/v1/auth/me",
    "/api/v1/exams?limit=20",
    "/api/v1/analytics/me",
    "/api/v1/gamification/summary",
    "/api/v1/gamification/leaderboards?category=overall&limit=10",
]


async def one_request(
    client: httpx.AsyncClient, path: str, headers: dict[str, str]
) -> tuple[int, float]:
    started = time.perf_counter()
    try:
        response = await client.get(path, headers=headers)
        return response.status_code, time.perf_counter() - started
    except httpx.HTTPError:
        return 0, time.perf_counter() - started


async def run(args: argparse.Namespace) -> int:
    async with httpx.AsyncClient(base_url=args.base_url, timeout=args.timeout) as client:
        login = await client.post(
            "/api/v1/auth/login",
            json={"email": args.email, "password": args.password},
        )
        if login.status_code != 200:
            print(f"login failed: {login.status_code} {login.text[:200]}")
            return 2
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        semaphore = asyncio.Semaphore(args.concurrency)

        async def bounded(index: int) -> tuple[int, float]:
            async with semaphore:
                return await one_request(
                    client, DEFAULT_PATHS[index % len(DEFAULT_PATHS)], headers
                )

        started = time.perf_counter()
        results = await asyncio.gather(*(bounded(i) for i in range(args.requests)))
        elapsed = time.perf_counter() - started

    latencies = sorted(ms for _, ms in results)
    errors = sum(1 for status, _ in results if status < 200 or status >= 400)
    p95 = latencies[min(len(latencies) - 1, int(len(latencies) * 0.95))]
    print(f"requests={len(results)} concurrency={args.concurrency} errors={errors}")
    print(f"elapsed={elapsed:.2f}s throughput={len(results) / elapsed:.1f} req/s")
    print(
        f"latency_ms avg={statistics.mean(latencies) * 1000:.1f} "
        f"p50={statistics.median(latencies) * 1000:.1f} "
        f"p95={p95 * 1000:.1f} max={max(latencies) * 1000:.1f}"
    )
    if args.fail_error_rate is not None:
        rate = errors / max(1, len(results))
        if rate > args.fail_error_rate:
            print(f"error rate {rate:.1%} exceeded limit {args.fail_error_rate:.1%}")
            return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--email", default="demo@example.com")
    parser.add_argument("--password", default="DemoPass123")
    parser.add_argument("--requests", type=int, default=200)
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--fail-error-rate", type=float, default=None)
    args = parser.parse_args()
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())

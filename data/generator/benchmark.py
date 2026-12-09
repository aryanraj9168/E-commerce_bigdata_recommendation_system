#!/usr/bin/env python3
"""
Data Generation Benchmark Script
Measures generation throughput at small / medium / large scale.
Results are stored in docs/benchmark_report.json
"""
import os
import sys
import json
import time
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

SCALES = {
    "small":  {"users":  10_000, "products":  5_000, "events":   100_000},
    "medium": {"users": 100_000, "products": 50_000, "events": 1_000_000},
    "large":  {"users": 500_000, "products":100_000, "events":10_000_000},
}


def run_benchmark(scale: str, output_dir: str = "/tmp/benchmark") -> dict:
    cfg = SCALES[scale]
    print(f"\n{'='*60}")
    print(f"  Benchmarking scale: {scale.upper()}")
    print(f"  Users: {cfg['users']:,}  Products: {cfg['products']:,}  Events: {cfg['events']:,}")
    print(f"{'='*60}")

    out = Path(output_dir) / scale
    out.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable, "generate_data.py",
        "--users",    str(cfg["users"]),
        "--products", str(cfg["products"]),
        "--events",   str(cfg["events"]),
        "--output",   str(out),
        "--format",   "csv",
        "--seed",     "42",
    ]

    start = time.time()
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=Path(__file__).parent)
    elapsed = time.time() - start

    # Parse stats from generation_report.json
    report_path = out / "generation_report.json"
    if report_path.exists():
        with open(report_path) as f:
            report = json.load(f)
        stats = report.get("output_stats", {})
    else:
        stats = {}

    # Calculate output size
    total_size_bytes = sum(
        f.stat().st_size for f in out.rglob("*.csv")
    )

    return {
        "scale": scale,
        "config": cfg,
        "elapsed_seconds": round(elapsed, 2),
        "events_per_second": round(cfg["events"] / elapsed, 0),
        "total_size_mb": round(total_size_bytes / 1024 / 1024, 2),
        "output_stats": stats,
        "success": result.returncode == 0,
        "timestamp": datetime.now().isoformat(),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scale", choices=["small", "medium", "large", "all"],
                        default="all")
    parser.add_argument("--output-dir", default="/tmp/benchmark")
    parser.add_argument("--report-dir", default="../../docs")
    args = parser.parse_args()

    scales = list(SCALES.keys()) if args.scale == "all" else [args.scale]
    results = []

    for scale in scales:
        result = run_benchmark(scale, args.output_dir)
        results.append(result)

        print(f"\n  ✓ Scale={scale}: {result['elapsed_seconds']:.2f}s | "
              f"{result['events_per_second']:,.0f} events/sec | "
              f"{result['total_size_mb']:.1f} MB")

    # Save report
    report_dir = Path(args.report_dir)
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "benchmark_report.json"

    report = {
        "title": "E-Commerce Big Data Generator Benchmark",
        "description": "Throughput benchmarks for synthetic data generation at different scales",
        "benchmarks": results,
        "system": {
            "python_version": sys.version,
            "platform": sys.platform,
        },
        "generated_at": datetime.now().isoformat(),
    }

    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"\n{'='*60}")
    print(f"  Benchmark Summary")
    print(f"{'='*60}")
    for r in results:
        status = "✓" if r["success"] else "✗"
        print(f"  {status} {r['scale']:8s}: {r['elapsed_seconds']:8.2f}s  "
              f"{r['events_per_second']:>12,.0f} events/sec  "
              f"{r['total_size_mb']:8.1f} MB")
    print(f"\n  Report saved: {report_path}")


if __name__ == "__main__":
    main()

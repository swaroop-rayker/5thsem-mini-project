"""End-to-end latency benchmarking tool for Skin Fungal Deep Learning Inference."""

import io
import time
import numpy as np
from PIL import Image
import torch

from app.services.image_processor import process_image_full
from app.services.model_engine import get_inference_engine


def generate_benchmark_image(width: int = 512, height: int = 512) -> bytes:
    """Generates synthetic high-resolution image buffer for latency evaluation."""
    img = Image.new("RGB", (width, height), color=(210, 105, 30))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def run_latency_benchmark(num_iterations: int = 50) -> None:
    """Runs repeated inference passes and computes percentiles (p50, p90, p95, p99)."""
    print("=" * 70)
    print("SKIN FUNGAL DETECTION INFERENCE LATENCY BENCHMARK (NFR-001 AUDIT)")
    print("=" * 70)

    engine = get_inference_engine()
    raw_sample = generate_benchmark_image(512, 512)

    # Warmup pass
    print("\nExecuting model warm-up pass...")
    tensor, pil_im, _ = process_image_full(raw_sample)
    _ = engine.predict(tensor, pil_image=pil_im)
    print("Warm-up complete. Starting benchmark iterations...")

    preprocess_latencies: list[float] = []
    forward_latencies: list[float] = []
    total_latencies: list[float] = []

    for i in range(1, num_iterations + 1):
        t0 = time.perf_counter()

        # Step 1: Preprocessing
        tensor, pil_im, _ = process_image_full(raw_sample)
        t1 = time.perf_counter()

        # Step 2: PyTorch Model Forward Pass
        result = engine.predict(tensor, pil_image=pil_im)
        t2 = time.perf_counter()

        prep_ms = (t1 - t0) * 1000.0
        fwd_ms = (t2 - t1) * 1000.0
        tot_ms = (t2 - t0) * 1000.0

        preprocess_latencies.append(prep_ms)
        forward_latencies.append(fwd_ms)
        total_latencies.append(tot_ms)

        if i % 10 == 0 or i == num_iterations:
            print(f"Iteration {i:2d}/{num_iterations}: Total={tot_ms:6.2f}ms (Prep={prep_ms:5.2f}ms, Fwd={fwd_ms:5.2f}ms)")

    # Compute Statistical Percentiles
    p50 = float(np.percentile(total_latencies, 50))
    p90 = float(np.percentile(total_latencies, 90))
    p95 = float(np.percentile(total_latencies, 95))
    p99 = float(np.percentile(total_latencies, 99))
    mean_val = float(np.mean(total_latencies))
    min_val = float(np.min(total_latencies))
    max_val = float(np.max(total_latencies))

    fwd_p95 = float(np.percentile(forward_latencies, 95))
    prep_p95 = float(np.percentile(preprocess_latencies, 95))

    print("\n" + "-" * 70)
    print("EMPIRICAL LATENCY BENCHMARK RESULTS")
    print("-" * 70)
    print(f"Total Iterations:      {num_iterations}")
    print(f"Execution Device:      {engine.device}")
    print(f"Min Latency:           {min_val:6.2f} ms")
    print(f"Mean Latency:          {mean_val:6.2f} ms")
    print(f"Median (p50):          {p50:6.2f} ms")
    print(f"p90 Latency:           {p90:6.2f} ms")
    print(f"p95 Latency:           {p95:6.2f} ms  <-- Target: <300.00 ms")
    print(f"p99 Latency:           {p99:6.2f} ms")
    print(f"Max Latency:           {max_val:6.2f} ms")
    print(f"Breakdown (p95):       Preprocessing: {prep_p95:5.2f} ms | Forward Pass: {fwd_p95:5.2f} ms")
    print("-" * 70)

    if p95 < 300.0:
        print("[SUCCESS] NFR-001 Latency Target Satisfied! (p95 < 300 ms SLA)")
    else:
        print("[WARNING] p95 exceeded 300 ms SLA boundary.")
    print("=" * 70)


if __name__ == "__main__":
    run_latency_benchmark(num_iterations=50)


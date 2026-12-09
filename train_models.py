"""
Root-level runner for training Spark ML models & datasets.
Executes the end-to-end PySpark pipeline:
ETL -> K-Means Diagnostics & Profiling -> ALS Hyperparameter Tuning -> Segment-Aware Re-ranking -> Evaluation.
"""
import sys
import os

# Set UTF-8 encoding for Windows console output
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from bigdata.ml_engine.pipeline import run_full_pipeline

if __name__ == "__main__":
    result = run_full_pipeline()
    print("\nTraining completed successfully:", result["status"])

"""Reproducible end-to-end orchestrator for Zippto Night Owl M1 independent audit."""
import subprocess
import sys
import time
import datetime as dt
import platform
from pathlib import Path
from config import AUDIT_DIR

STEPS = [
    "01_data_profiling.py",
    "02_data_cleaning.py",
    "03_duplicate_validation.py",
    "04_timestamp_validation.py",
    "05_business_rule_validation.py",
    "06_referential_integrity.py",
    "07_experiment_validation.py",
    "execute_sql_duckdb.py",
    "08_final_validation.py",
    "09_generate_charts.py",
]


def main():
    py_dir = Path(__file__).resolve().parent
    log_path = AUDIT_DIR / "execution_log.txt"
    t0 = time.time()
    lines = []

    def log(msg):
        ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        line = f"[{ts}] {msg}"
        print(line, flush=True)
        lines.append(line)

    log("=== Zippto Night Owl M1 Independent Audit Pipeline START ===")
    log(f"Python: {platform.python_version()} | Platform: {platform.platform()}")
    log(f"Working dir: {py_dir}")

    for step in STEPS:
        step_t0 = time.time()
        log(f"Running {step} ...")
        proc = subprocess.run(
            [sys.executable, str(py_dir / step)],
            cwd=str(py_dir),
            capture_output=True,
            text=True,
        )
        elapsed = time.time() - step_t0
        if proc.stdout.strip():
            for ln in proc.stdout.strip().splitlines():
                log(f"  OUT: {ln}")
        if proc.stderr.strip():
            for ln in proc.stderr.strip().splitlines():
                log(f"  ERR: {ln}")
        if proc.returncode != 0:
            log(f"FAILED: {step} exited with code {proc.returncode} after {elapsed:.2f}s")
            log_path.write_text("\n".join(lines) + "\n")
            sys.exit(proc.returncode)
        log(f"OK: {step} ({elapsed:.2f}s)")

    total = time.time() - t0
    log(f"=== Pipeline COMPLETED SUCCESSFULLY in {total:.2f}s ===")
    log_path.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()

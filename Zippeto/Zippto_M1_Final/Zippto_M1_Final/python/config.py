"""Central configuration for the Zippto Night Owl M1 independent audit pipeline."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEANED_DIR = BASE_DIR / "data" / "cleaned"
AUDIT_DIR = BASE_DIR / "audit_evidence"
REPORT_DIR = BASE_DIR / "report"
CHARTS_DIR = REPORT_DIR / "charts"
SQL_DIR = BASE_DIR / "sql"

# Ensure output directories exist
for d in (CLEANED_DIR, AUDIT_DIR, CHARTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

# Raw source files
SOURCE_FILES = {
    "orders": RAW_DIR / "orders.csv",
    "customers": RAW_DIR / "customers.csv",
    "stores": RAW_DIR / "stores.csv",
    "riders": RAW_DIR / "riders.csv",
    "experiment_assignment": RAW_DIR / "experiment_assignment.csv",
}

# Business & calendar definitions (from questions.md / README.md)
LAUNCH_TS_IST = "2026-09-28 00:00:00"
CUTOFF_TS_IST = "2026-11-23 00:00:00"  # End of 16-week window (Aug 3 + 112 days)
NIGHT_HOURS = (0, 1, 2, 3)  # 00:00 <= t < 04:00 IST

# Explicit canonical city mapping (lookup key = stripped + lowercased raw string)
CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

CANONICAL_CITIES = ("Bengaluru", "Gurugram", "Hyderabad", "Mumbai")
VALID_STATUSES = ("DELIVERED", "REFUNDED", "CANCELLED")
VALID_SOURCE_SYSTEMS = ("app", "legacy_pos")
VALID_EXPERIMENT_GROUPS = ("control", "free_delivery")

# Required columns in orders.csv (must never be null)
ORDER_REQUIRED_COLS = [
    "order_id",
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at",
    "source_system",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "is_test",
]

# Normalized business attributes compared when auditing duplicate groups
DUP_COMPARE_COLS = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at_ist",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code_norm",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]

# Source precedence for deterministic cross-system deduplication
SOURCE_PRECEDENCE = {"app": 0, "legacy_pos": 1}

UTC_TO_IST_MINUTES = 330  # +05:30

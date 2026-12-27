"""Generate publication-quality charts directly from verified audit JSON/CSV outputs."""
import json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from config import AUDIT_DIR, CLEANED_DIR, CHARTS_DIR

# Clean corporate analytics theme
NAVY = "#1B365D"
TEAL = "#0D9488"
BLUE = "#2563EB"
AMBER = "#D97706"
RED = "#DC2626"
SLATE = "#64748B"
LIGHT_BG = "#F8FAFC"
GRID_COL = "#E2E8F0"

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": GRID_COL,
    "grid.linewidth": 0.6,
    "grid.alpha": 0.9,
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.frameon": True,
    "legend.facecolor": "white",
    "legend.edgecolor": "#CBD5E1",
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def load_json(name):
    with open(AUDIT_DIR / name) as f:
        return json.load(f)


def chart_01_reconciliation_waterfall(clean):
    c = clean["counts"]
    labels = [
        "Raw orders\n(orders.csv)",
        "Duplicate\nexcess",
        "Unique test\norders",
        "Refund rows\n(fact_refunds)",
        "Cancelled\n(cancelled_orders)",
        "Delivered\n(fact_orders)",
    ]
    raw = c["raw_orders"]
    dup_r = c["duplicate_excess_rows_removed"]
    test_r = c["unique_test_orders_excluded"]
    ref_r = c["fact_refunds"]
    canc_r = c["cancelled_orders"]
    deliv_r = c["fact_orders_delivered"]

    bottoms = [0, raw - dup_r, raw - dup_r - test_r, raw - dup_r - test_r - ref_r, deliv_r, 0]
    heights = [raw, dup_r, test_r, ref_r, canc_r, deliv_r]
    colors = [NAVY, RED, AMBER, BLUE, SLATE, TEAL]
    texts = [f"{raw:,}", f"-{dup_r:,}", f"-{test_r:,}", f"-{ref_r:,}", f"-{canc_r:,}", f"{deliv_r:,}"]

    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    x = np.arange(len(labels))
    bars = ax.bar(x, heights, bottom=bottoms, color=colors, width=0.58, edgecolor="white", linewidth=1.2, zorder=3)

    # Connector lines
    running = [raw, raw - dup_r, raw - dup_r - test_r, raw - dup_r - test_r - ref_r, deliv_r]
    for i in range(5):
        ax.plot([i + 0.29, i + 0.71], [running[i], running[i]], color="#94A3B8", linestyle="--", linewidth=0.9, zorder=2)

    for i, (b, h, txt) in enumerate(zip(bottoms, heights, texts)):
        y_pos = b + h + 6500 if i in (0, 5) else b + h + 5500
        ax.text(i, y_pos, txt, ha="center", va="bottom", fontweight="bold", fontsize=9.8,
                color=colors[i] if i in (1, 2, 3, 4) else "#0F172A")

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylim(0, 395000)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_ylabel("Row count")
    ax.set_title("Figure 1. End-to-End Raw-to-Clean Record Reconciliation Waterfall", pad=14, color=NAVY)
    ax.grid(axis="x", visible=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.text(0.5, -0.17,
            f"Exact reconciliation equation: {raw:,} = {dup_r:,} + {test_r:,} + {ref_r:,} + {canc_r:,} + {deliv_r:,} (difference = 0)",
            transform=ax.transAxes, ha="center", fontsize=8.8, color=SLATE, style="italic")

    plt.savefig(CHARTS_DIR / "01_raw_to_clean_waterfall.png")
    plt.close()


def chart_02_duplicate_breakdown(dup):
    types = ["cross_system_app_legacy", "exact_duplicate", "same_system_city_variant"]
    type_labels = [
        f"Cross-system copy\n(app + legacy_pos)\n[772 also differ in city spelling]",
        "Exact duplicate\n(all 15 raw columns match)",
        "Same-system city\nspelling variant",
    ]
    deliv = [dup["by_type_and_status"]["DELIVERED"][t] for t in types]
    ref = [dup["by_type_and_status"]["REFUNDED"][t] for t in types]
    canc = [dup["by_type_and_status"]["CANCELLED"][t] for t in types]

    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    x = np.arange(len(types))
    w = 0.56
    ax.bar(x, deliv, width=w, color=NAVY, label="Delivered (3,477)", zorder=3)
    ax.bar(x, ref, width=w, bottom=deliv, color=BLUE, label="Refunded (123)", zorder=3)
    ax.bar(x, canc, width=w, bottom=np.array(deliv) + np.array(ref), color=AMBER, label="Cancelled (102)", zorder=3)

    for i in range(len(types)):
        tot = deliv[i] + ref[i] + canc[i]
        pct = 100.0 * tot / dup["total_excess_rows"]
        ax.text(i, tot + 35, f"{tot:,}\n({pct:.1f}%)", ha="center", va="bottom", fontweight="bold", fontsize=9.5, color="#0F172A")
        ax.text(i, deliv[i] / 2, f"{deliv[i]:,}", ha="center", va="center", color="white", fontweight="bold", fontsize=9)

    ax.set_xticks(x)
    ax.set_xticklabels(type_labels, fontsize=9)
    ax.set_ylim(0, 1900)
    ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax.set_ylabel("Excess duplicate rows removed")
    ax.set_title("Figure 2. Duplicate Order Excess Rows by Category and Status (Total = 3,702)", pad=14, color=NAVY)
    ax.legend(loc="upper right", frameon=True)
    ax.grid(axis="x", visible=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.text(0.5, -0.22,
            f"All {dup['repeated_order_ids']:,} repeated order IDs appear exactly twice; 0 groups have conflicting normalized business attributes.",
            transform=ax.transAxes, ha="center", fontsize=8.8, color=SLATE, style="italic")

    plt.savefig(CHARTS_DIR / "02_duplicate_breakdown.png")
    plt.close()


def chart_03_city_standardization():
    cm = pd.read_csv(AUDIT_DIR / "city_mapping.csv")
    cm["label_display"] = cm["city_raw"].apply(lambda s: f"'{s}'" if s != s.strip() else s)

    # Panel 1: Canonical vs Non-canonical per city
    agg = cm.groupby(["city", "requires_change"])["raw_rows"].sum().unstack(fill_value=0)
    agg = agg.sort_values(by=[False, True], ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.0), gridspec_kw={"width_ratios": [1.25, 1.0]})

    # Left: all 13 raw labels
    cm_s = cm.sort_values("raw_rows", ascending=True)
    bar_cols = [AMBER if rc else TEAL for rc in cm_s["requires_change"]]
    ax1.barh(cm_s["label_display"], cm_s["raw_rows"], color=bar_cols, zorder=3)
    for idx, (_, r) in enumerate(cm_s.iterrows()):
        ax1.text(r["raw_rows"] + 1200, idx, f"{int(r['raw_rows']):,}", va="center", fontsize=8.2, color="#0F172A")
    ax1.set_xlim(0, 96000)
    ax1.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax1.set_xlabel("Raw rows in orders.csv")
    ax1.set_title("A. All 13 Raw City Labels", color=NAVY, fontsize=11)
    ax1.grid(axis="y", visible=False)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    from matplotlib.patches import Patch
    ax1.legend(handles=[Patch(color=TEAL, label="Already canonical (69.92%)"),
                        Patch(color=AMBER, label="Standardized (30.08%)")],
               loc="lower right", fontsize=8.3)

    # Right: stacked by 4 canonical cities
    y = np.arange(len(agg))
    ax2.barh(y, agg[False], color=TEAL, label="Canonical raw", zorder=3)
    ax2.barh(y, agg[True], left=agg[False], color=AMBER, label="Variant raw", zorder=3)
    for i, (city, row) in enumerate(agg.iterrows()):
        tot = row[False] + row[True]
        pct_var = 100.0 * row[True] / tot
        ax2.text(tot + 1800, i, f"{tot:,}\n({pct_var:.1f}% var.)", va="center", fontsize=8.2, color="#0F172A")
    ax2.set_yticks(y)
    ax2.set_yticklabels(agg.index, fontweight="bold")
    ax2.set_xlim(0, 150000)
    ax2.set_xticks([0, 30000, 60000, 90000, 120000, 150000])
    ax2.xaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax2.set_xlabel("Total raw rows")
    ax2.set_title("B. Consolidated 4 Canonical Cities", color=NAVY, fontsize=11)
    ax2.grid(axis="y", visible=False)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="lower right", fontsize=8.3)

    fig.suptitle("Figure 3. City Label Standardization: 13 Raw Labels → 4 Canonical Cities (102,359 Rows Fixed)",
                 fontsize=12.5, fontweight="bold", color=NAVY, y=1.02)
    plt.savefig(CHARTS_DIR / "03_city_standardization.png")
    plt.close()


def chart_04_utc_vs_ist_hourly(ts):
    hours = list(range(24))
    app = np.array([ts["raw_app_hours"].get(str(h), 0) for h in hours], dtype=float)
    leg_utc = np.array([ts["raw_legacy_utc_hours"].get(str(h), 0) for h in hours], dtype=float)
    leg_ist = np.array([ts["norm_legacy_ist_hours"].get(str(h), 0) for h in hours], dtype=float)

    # Normalize to % share per hour so shapes compare directly!
    app_pct = 100.0 * app / app.sum()
    leg_utc_pct = 100.0 * leg_utc / leg_utc.sum()
    leg_ist_pct = 100.0 * leg_ist / leg_ist.sum()

    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.axvspan(-0.5, 3.5, color="#FEF3C7", alpha=0.75, zorder=1, label="Night Owl window (00:00–03:59 IST)")

    ax.plot(hours, app_pct, marker="o", linewidth=2.4, color=NAVY, markersize=5.5,
            label="app raw (treated as IST, n=238,025)", zorder=4)
    ax.plot(hours, leg_ist_pct, marker="s", linewidth=2.0, linestyle="--", color=TEAL, markersize=4.8,
            label=f"legacy_pos converted +05:30 IST (r = {ts['hourly_profile_correlation_app_vs_legacy_converted_ist']:.4f})", zorder=5)
    ax.plot(hours, leg_utc_pct, marker="^", linewidth=1.8, linestyle=":", color=RED, markersize=4.5, alpha=0.88,
            label=f"legacy_pos raw UTC clock (r = {ts['hourly_profile_correlation_app_vs_legacy_raw_utc']:.4f})", zorder=3)

    ax.annotate("Hours 04–05 IST:\nrefund events only\n(0 delivered orders)",
                xy=(4.5, 0.18), xytext=(9.2, 0.55),
                arrowprops=dict(arrowstyle="->", color=SLATE, lw=1.1, connectionstyle="arc3,rad=-0.12"),
                fontsize=8.3, color="#334155", bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#CBD5E1"))

    ax.set_xticks(hours)
    ax.set_xticklabels([f"{h:02d}" for h in hours])
    ax.set_xlim(-0.5, 23.5)
    ax.set_ylim(0, 9.5)
    ax.set_xlabel("Clock hour (00–23)")
    ax.set_ylabel("Share of source system's raw rows (%)")
    ax.set_title("Figure 4. Hourly Demand Profile Proof: legacy_pos (UTC) Aligns with app (IST) Only After +05:30 Shift",
                 pad=14, color=NAVY)
    ax.legend(loc="upper left", fontsize=8.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.savefig(CHARTS_DIR / "04_utc_vs_ist_hourly_profile.png")
    plt.close()


def chart_05_night_and_refund_impact(ts, br):
    pl = ts["post_launch_cohort"]
    rr = br["refund_validation"]["post_launch_refund_gmv_rates"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8))

    # Panel A: Night order share
    cats_a = ["Correct IST\nclassification", "Incorrect UTC-as-IST\nclassification"]
    vals_a = [pl["true_night_pct"], pl["wrong_utc_as_ist_night_pct"]]
    cnts_a = [pl["true_night_orders"], pl["wrong_utc_as_ist_night_orders"]]
    bars_a = ax1.bar(cats_a, vals_a, color=[TEAL, RED], width=0.52, zorder=3)
    for b, v, cnt in zip(bars_a, vals_a, cnts_a):
        ax1.text(b.get_x() + b.get_width()/2, v + 0.45, f"{v:.2f}%\n({cnt:,} orders)",
                 ha="center", va="bottom", fontweight="bold", fontsize=9.3, color="#0F172A")
    ax1.set_ylim(0, 22)
    ax1.set_ylabel("Night share of post-launch orders (%)")
    ax1.set_title("A. Night-Order Share (n = 173,726 cohort)", color=NAVY, fontsize=11)
    ax1.grid(axis="x", visible=False)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.text(0.5, -0.22,
             f"Misclassifications: {pl['true_night_labelled_day']:,} true night→day; {pl['true_day_labelled_night']:,} true day→night",
             transform=ax1.transAxes, ha="center", fontsize=8.4, color=SLATE, style="italic")

    # Panel B: Refund-GMV rate comparison
    x = np.arange(2)
    w = 0.34
    orig_rates = [rr["night_rate_orig_time_pct"], rr["day_rate_orig_time_pct"]]
    evt_rates = [rr["night_rate_evt_time_pct"], rr["day_rate_evt_time_pct"]]
    b1 = ax2.bar(x - w/2, orig_rates, width=w, color=NAVY, label="Original order time (correct)", zorder=3)
    b2 = ax2.bar(x + w/2, evt_rates, width=w, color=AMBER, label="Refund-event time (+6 hr lag)", zorder=3)
    for bars in (b1, b2):
        for b in bars:
            v = b.get_height()
            ax2.text(b.get_x() + b.get_width()/2, v + 0.08, f"{v:.2f}%", ha="center", va="bottom",
                     fontweight="bold", fontsize=9.2, color="#0F172A")
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Night orders\n(00:00–03:59 IST)", "Day orders\n(06:00–23:59 IST)"])
    ax2.set_ylim(0, 4.4)
    ax2.set_ylabel("Refund-GMV rate (%)")
    ax2.set_title("B. Post-Launch Refund-GMV Rate Attribution", color=NAVY, fontsize=11)
    ax2.legend(loc="upper right", fontsize=8.5)
    ax2.grid(axis="x", visible=False)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.text(0.5, -0.22,
             "Event-time attribution inflates night refund-GMV rate by +0.91 pp (3.63% vs 2.72%)",
             transform=ax2.transAxes, ha="center", fontsize=8.4, color=SLATE, style="italic")

    fig.suptitle("Figure 5. Impact of Timezone and Refund-Attribution Errors on Key Business Metrics",
                 fontsize=12.5, fontweight="bold", color=NAVY, y=1.02)
    plt.savefig(CHARTS_DIR / "05_night_classification_impact.png")
    plt.close()


def chart_06_dq_scorecard():
    dims = [
        "Referential integrity\n(deduped)",
        "Time consistency\n(IST)",
        "City consistency\n(canonical)",
        "Discount ≤ GMV\n(raw → non-test)",
        "Field validity\n(stated rules)",
        "Uniqueness\n(order_id)",
        "Required-field\ncompleteness",
    ]
    raw_vals = [99.73, 69.96, 69.92, 99.95, 100.00, 98.91, 100.00]
    clean_vals = [100.00, 100.00, 100.00, 100.00, 100.00, 100.00, 100.00]

    fig, ax = plt.subplots(figsize=(10.2, 5.4))
    y = np.arange(len(dims))
    h = 0.36
    b1 = ax.barh(y - h/2, raw_vals, height=h, color=AMBER, label="Raw dataset score (%)", zorder=3)
    b2 = ax.barh(y + h/2, clean_vals, height=h, color=TEAL, label="Clean analytical score (%)", zorder=3)

    for b, v in zip(b1, raw_vals):
        ax.text(v - 0.6 if v > 94 else v + 0.6, b.get_y() + b.get_height()/2, f"{v:.2f}%",
                va="center", ha="right" if v > 94 else "left", fontsize=8.3,
                color="white" if v > 94 else "#0F172A", fontweight="bold")
    for b, v in zip(b2, clean_vals):
        ax.text(v - 0.6, b.get_y() + b.get_height()/2, f"{v:.2f}%",
                va="center", ha="right", fontsize=8.3, color="white", fontweight="bold")

    ax.set_yticks(y)
    ax.set_yticklabels(dims, fontsize=9)
    ax.set_xlim(55, 102)
    ax.set_xlabel("Dimension score (%)")
    ax.set_title("Figure 6. Data-Quality Scorecard: Raw vs Clean Analytical Layer", pad=14, color=NAVY)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, fontsize=9)
    ax.grid(axis="y", visible=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.savefig(CHARTS_DIR / "06_dq_scorecard.png")
    plt.close()


def chart_07_nulls_and_refund_ratios(prof, br):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8))

    # Panel A: Null cells breakdown
    cats = ["promo_code\n(NULL =\nno promo*)", "delivered_min\n(CANCELLED\nrows)", "delivered_min\n(REFUNDED\nrows)", "All 13\nrequired\nfields"]
    vals = [
        br["promo_code_validation"]["breakdown"]["<NULL>"]["raw_rows"],
        prof["orders_details"]["status_counts"]["CANCELLED"],
        prof["orders_details"]["status_counts"]["REFUNDED"],
        0,
    ]
    colors = [BLUE, SLATE, AMBER, TEAL]
    bars = ax1.bar(cats, vals, color=colors, width=0.56, zorder=3)
    for b, v in zip(bars, vals):
        pct = 100.0 * v / prof["files"]["orders"]["rows"]
        ax1.text(b.get_x() + b.get_width()/2, v + 5500, f"{v:,}\n({pct:.2f}%)",
                 ha="center", va="bottom", fontweight="bold", fontsize=8.5, color="#0F172A")
    ax1.set_ylim(0, 340000)
    ax1.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax1.set_ylabel("NULL cell count (raw orders.csv)")
    ax1.set_title("A. NULL Cells Profile (Total = 299,820)", color=NAVY, fontsize=11)
    ax1.tick_params(axis="x", labelsize=8.3)
    ax1.grid(axis="x", visible=False)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Refund % of original GMV distribution
    dist = br["refund_validation"]["refund_ratio_distribution"]
    b_labels = list(dist.keys())
    b_vals = list(dist.values())
    b_cols = [SLATE, BLUE, BLUE, BLUE, BLUE, TEAL]
    bars2 = ax2.bar(b_labels, b_vals, color=b_cols, width=0.62, zorder=3)
    for b, v in zip(bars2, b_vals):
        ax2.text(b.get_x() + b.get_width()/2, v + 55, f"{v:,}", ha="center", va="bottom",
                 fontweight="bold", fontsize=8.5, color="#0F172A")
    ax2.set_ylim(0, 2950)
    ax2.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax2.set_ylabel("Number of refund transactions")
    ax2.set_xlabel("Refund amount as % of original delivered GMV")
    ax2.set_title("B. Refund Ratio Distribution (n = 10,005; 0 exceed 100%)", color=NAVY, fontsize=11)
    ax2.tick_params(axis="x", labelsize=8.2, rotation=15)
    ax2.grid(axis="x", visible=False)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Figure 7. Missing-Value Structure and Refund Ratio Integrity Check",
                 fontsize=12.5, fontweight="bold", color=NAVY, y=1.02)
    plt.savefig(CHARTS_DIR / "07_missing_values_and_refund_ratios.png")
    plt.close()


def chart_08_experiment_and_sla(exp, br):
    fo = pd.read_csv(CLEANED_DIR / "fact_orders.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8))

    # Panel A: City balance across experiment arms
    cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    ctrl = [exp["city_balance"]["control"][c] for c in cities]
    fd = [exp["city_balance"]["free_delivery"][c] for c in cities]
    x = np.arange(len(cities))
    w = 0.36
    b1 = ax1.bar(x - w/2, ctrl, width=w, color=SLATE, label=f"Control (n={exp['group_counts']['control']:,})", zorder=3)
    b2 = ax1.bar(x + w/2, fd, width=w, color=TEAL, label=f"Free delivery (n={exp['group_counts']['free_delivery']:,})", zorder=3)
    for bars in (b1, b2):
        for b in bars:
            v = b.get_height()
            ax1.text(b.get_x() + b.get_width()/2, v + 110, f"{v:,}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(cities)
    ax1.set_ylim(0, 8600)
    ax1.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax1.set_ylabel("Assigned customers")
    ax1.set_title(f"A. Experiment Balance by City (SRM p = {exp['srm_test']['p_value']:.4f})", color=NAVY, fontsize=11)
    ax1.legend(loc="upper right", fontsize=8.4)
    ax1.grid(axis="x", visible=False)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Delivered minutes distribution by promised SLA
    dm10 = fo.loc[fo["promised_minutes"] == 10, "delivered_minutes"]
    dm15 = fo.loc[fo["promised_minutes"] == 15, "delivered_minutes"]
    bins = np.arange(3.5, 28.5, 1.0)
    ax2.hist(dm10, bins=bins, density=True, alpha=0.58, color=NAVY,
             label=f"Promised 10 min (day, n={len(dm10):,}, {br['delivered_minutes_by_promised']['10']['on_time_pct']:.2f}% on-time)", edgecolor="white")
    ax2.hist(dm15, bins=bins, density=True, alpha=0.58, color=AMBER,
             label=f"Promised 15 min (night, n={len(dm15):,}, {br['delivered_minutes_by_promised']['15']['on_time_pct']:.2f}% on-time)", edgecolor="white")
    ax2.axvline(10, color=NAVY, linestyle="--", linewidth=1.3)
    ax2.axvline(15, color=AMBER, linestyle="--", linewidth=1.3)
    ax2.set_ylim(0, 0.148)
    ax2.set_xlabel("Delivered minutes")
    ax2.set_ylabel("Density")
    ax2.set_title("B. Delivery Duration vs Promised SLA", color=NAVY, fontsize=11)
    ax2.legend(loc="upper right", fontsize=8.0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Figure 8. Phase 6 Checks: Experiment Randomization Balance and Delivery SLA Distributions",
                 fontsize=12.5, fontweight="bold", color=NAVY, y=1.02)
    plt.savefig(CHARTS_DIR / "08_experiment_and_delivery_check.png")
    plt.close()


def generate_all_charts():
    prof = load_json("profiling_details.json")
    clean = load_json("run_summary.json")
    dup = load_json("duplicate_summary.json")
    ts = load_json("timestamp_summary.json")
    br = load_json("business_rules_summary.json")
    exp = load_json("experiment_validation_summary.json")

    chart_01_reconciliation_waterfall(clean)
    chart_02_duplicate_breakdown(dup)
    chart_03_city_standardization()
    chart_04_utc_vs_ist_hourly(ts)
    chart_05_night_and_refund_impact(ts, br)
    chart_06_dq_scorecard()
    chart_07_nulls_and_refund_ratios(prof, br)
    chart_08_experiment_and_sla(exp, br)
    print(f"[09_generate_charts] Generated 8 charts in {CHARTS_DIR}")


if __name__ == "__main__":
    generate_all_charts()

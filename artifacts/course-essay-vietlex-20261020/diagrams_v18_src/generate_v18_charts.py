from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

OUT_DIR = Path(r"D:\Download\ProfessionalLegalRAG\artifacts\course-essay-vietlex-20261020\diagrams_v18")
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["font.size"] = 12
plt.rcParams["axes.edgecolor"] = "#000000"
plt.rcParams["axes.linewidth"] = 1.2


def make_chart_1() -> None:
    """31-question domain comparison: Baseline 17/11 (13/31) vs V4 18/11 (30/31)."""
    domains = [
        "Lao động\n(n=3)",
        "Thực tập\n(n=3)",
        "BHXH\n(n=2)",
        "Vay & HĐ\n(n=3)",
        "Đất đai &\nCông chứng\n(n=3)",
        "HNGĐ\n(n=2)",
        "Giao thông\n(n=2)",
        "Doanh\nnghiệp\n(n=2)",
        "Thuế\n(n=2)",
        "Tố tụng\n(n=4)",
        "Ngoài PV &\nBịa đặt\n(n=5)",
    ]
    baseline = [2, 0, 1, 3, 0, 1, 0, 2, 1, 1, 2]
    totals = [3, 3, 2, 3, 3, 2, 2, 2, 2, 4, 5]
    v4 = [3, 3, 1, 3, 3, 2, 2, 2, 2, 4, 5]

    x = np.arange(len(domains))
    w = 0.36
    fig, ax = plt.subplots(figsize=(9.8, 4.9), dpi=180)
    b1 = ax.bar(x - w / 2, baseline, w, label="Baseline (17/11/2026): 13/31 PASS", color="#FFFFFF", edgecolor="#000000", hatch="///", linewidth=1.2)
    b2 = ax.bar(x + w / 2, v4, w, label="VietLex V4 (18/11/2026): 30/31 PASS (B02 đạt lại 19/11)", color="#000000", edgecolor="#000000", linewidth=1.2)
    ax.plot(x, totals, "k--o", linewidth=1.1, markersize=4.5, label="Số câu chuẩn theo miền (Tổng n=31)")

    for bar in b1:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.12, f"{int(h)}", ha="center", va="bottom", fontsize=10.5)
    for bar in b2:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.12, f"{int(h)}", ha="center", va="bottom", fontsize=10.5, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(domains, fontsize=10)
    ax.set_ylim(0, 6.2)
    ax.set_ylabel("Số câu hỏi đạt (PASS)", fontsize=12, fontweight="bold")
    ax.grid(axis="y", linestyle=(0, (1, 5)), color="#000000", linewidth=0.7)
    ax.legend(loc="upper left", frameon=True, framealpha=1.0, edgecolor="#000000", facecolor="#FFFFFF", fontsize=10.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "ch3-01-so-sanh-31-cau-theo-mien.png", dpi=180, facecolor="#FFFFFF")
    plt.close(fig)


def make_chart_2() -> None:
    """Latency distribution (TTFT vs Total time) across the 31 benchmark queries."""
    labels = [
        "L01", "L02", "L03", "T01", "T02", "T03", "B01", "B02*",
        "D01", "D02", "D03", "R01", "R02", "R03", "H01", "H02",
        "G01", "G02", "E01", "E02", "X01", "X02", "P01", "F02",
        "P02", "P03", "O01", "O02", "O03", "O04", "F01",
    ]
    ttft_s = [
        13.6638, 39.0999, 6.5091, 8.5126, 19.8008, 12.2676, 6.4413, 0.0,
        49.6284, 9.9218, 5.6781, 58.4693, 6.0893, 60.4349, 46.4078, 75.9374,
        6.1533, 5.0594, 4.8846, 8.1134, 39.8158, 42.2597, 44.8345, 38.5935,
        38.9710, 41.7971, 48.6500, 7.6250, 0.0, 5.9949, 6.6305,
    ]
    total_s = [
        16.359, 43.396, 10.704, 15.578, 30.552, 17.778, 9.877, 40.597,
        78.537, 12.414, 35.564, 61.224, 36.001, 65.053, 50.647, 79.277,
        10.482, 37.398, 6.939, 13.226, 42.529, 54.058, 54.787, 42.374,
        43.214, 47.080, 53.960, 11.487, 1.768, 10.000, 23.232,
    ]

    x = np.arange(len(labels))
    w = 0.72
    fig, ax = plt.subplots(figsize=(9.6, 4.8), dpi=180)
    tail_s = [max(0.0, t - tf) for t, tf in zip(total_s, ttft_s)]
    ax.bar(x, ttft_s, w, label="TTFT - Thời gian tới token đầu (s)", color="#000000", edgecolor="#000000")
    ax.bar(x, tail_s, w, bottom=ttft_s, label="Thời gian sinh phần còn lại đến hoàn tất (s)", color="#FFFFFF", edgecolor="#000000", hatch="///")
    ax.axhline(13.6638, color="#000000", linestyle=":", linewidth=1.3, label="Trung vị P50 TTFT = 13,66 s")
    ax.axhline(36.001, color="#000000", linestyle="--", linewidth=1.4, label="Trung vị P50 Tổng thời gian = 36,00 s")

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=9.5)
    ax.set_ylim(0, 92)
    ax.set_ylabel("Thời gian phản hồi (giây)", fontsize=12, fontweight="bold")
    ax.grid(axis="y", linestyle=(0, (1, 5)), color="#000000", linewidth=0.7)
    ax.legend(loc="upper right", ncol=2, frameon=True, framealpha=1.0, edgecolor="#000000", facecolor="#FFFFFF", fontsize=9.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "ch3-02-phan-bo-do-tre-31-cau.png", dpi=180, facecolor="#FFFFFF")
    plt.close(fig)


def make_chart_3() -> None:
    """Golden-50 & Ragas comparison: Baseline (03/11) vs V4 (18/11) + Latency tradeoff."""
    metrics = [
        "Doc\nRecall@24",
        "Doc\nRecall@3",
        "Article\nRecall@3",
        "Clause\nRecall@3",
        "Multi-hop\ncoverage",
        "Citation\nPrecision",
        "Ragas\nAccuracy",
        "Ragas\nCtx Recall",
        "Ragas\nCtx Prec",
        "Ragas\nFaithful.",
    ]
    base_vals = [1.0000, 1.0000, 0.9815, 0.9231, 0.9500, 0.9679, 0.9000, 0.9490, 0.8708, 0.8333]
    v4_vals = [1.0000, 0.9250, 0.9259, 0.6154, 0.8000, 0.8560, 0.8900, 0.9333, 0.8486, 0.7115]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.6), dpi=180, gridspec_kw={"width_ratios": [2.4, 1.0]})

    x = np.arange(len(metrics))
    w = 0.38
    ax1.bar(x - w / 2, base_vals, w, label="Baseline (03/11/2026)", color="#FFFFFF", edgecolor="#000000", hatch="/", linewidth=1.2)
    ax1.bar(x + w / 2, v4_vals, w, label="VietLex V4 (18/11/2026)", color="#000000", edgecolor="#000000", linewidth=1.2)
    ax1.set_xticks(x)
    ax1.set_xticklabels(metrics, fontsize=8.8)
    ax1.set_ylim(0, 1.16)
    ax1.set_ylabel("Giá trị chuẩn hóa (0 - 1)", fontsize=11, fontweight="bold")
    ax1.set_title("Chỉ số Truy hồi, Trích dẫn & Ragas", fontsize=11.5, fontweight="bold")
    ax1.grid(axis="y", linestyle=(0, (2, 6)), color="#000000", linewidth=1.0)
    ax1.legend(loc="lower left", frameon=True, framealpha=1.0, edgecolor="#000000", facecolor="#FFFFFF", fontsize=9.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    lat_labels = ["P50\n(Trung vị)", "P95\n(Phân vị 95)"]
    lx = np.arange(len(lat_labels))
    base_lat = [56.95, 62.65]
    v4_lat = [8.96, 44.82]
    b1 = ax2.bar(lx - w / 2, base_lat, w, label="Baseline", color="#FFFFFF", edgecolor="#000000", hatch="/", linewidth=1.2)
    b2 = ax2.bar(lx + w / 2, v4_lat, w, label="V4 (P50 nhanh 6,35x)", color="#000000", edgecolor="#000000", linewidth=1.2)
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width() / 2, h + 1.4, f"{h:.2f}s", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax2.set_xticks(lx)
    ax2.set_xticklabels(lat_labels, fontsize=10)
    ax2.set_ylim(0, 86)
    ax2.set_ylabel("Độ trễ (giây)", fontsize=11, fontweight="bold")
    ax2.set_title("Độ trễ hệ thống (t_total)", fontsize=11.5, fontweight="bold")
    ax2.grid(axis="y", linestyle=(0, (2, 6)), color="#000000", linewidth=1.0)
    ax2.legend(loc="upper left", frameon=True, framealpha=1.0, edgecolor="#000000", facecolor="#FFFFFF", fontsize=9)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout()
    fig.savefig(OUT_DIR / "ch3-03-golden50-va-ragas-tradeoff.png", dpi=180, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    make_chart_1()
    make_chart_2()
    make_chart_3()
    print("Generated 3 monochrome charts in", OUT_DIR)

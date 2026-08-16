"""报告图表渲染：matplotlib 生成 PNG（中文 YaHei）供 PPT/PDF 插入"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# 中文字体（Windows Microsoft YaHei / Linux Noto CJK）
_CN_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC"]
plt.rcParams["axes.unicode_minus"] = False


def _check_font():
    import matplotlib.font_manager as fm
    for p in _CN_FONT_CANDIDATES:
        if Path(p).exists():
            fm.fontManager.addfont(p)
            return Path(p).stem
    return None


_chart_dir = None


def set_chart_dir(d: Path):
    global _chart_dir
    _chart_dir = d
    d.mkdir(parents=True, exist_ok=True)


def _save(fig, name: str) -> str:
    """保存图表到 chart_dir，返回路径"""
    global _chart_dir
    _chart_dir = _chart_dir or Path("data/exports/charts")
    _chart_dir.mkdir(parents=True, exist_ok=True)
    path = _chart_dir / f"{name}.png"
    fig.savefig(path, dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return str(path)


def top10_chart(topics: list[dict]) -> str:
    """Top10 反馈类型横向条形图"""
    names = [t["name"] for t in topics]
    shares = [t["share_pct"] for t in topics]
    fig, ax = plt.subplots(figsize=(7, 3.6))
    colors = ["#EF4444" if s >= 5 else "#F59E0B" if s >= 3.5 else "#94A3B8" for s in shares]
    ax.barh(names[::-1], shares[::-1], color=colors[::-1])
    ax.set_xlabel("声量占比 (%)")
    ax.set_title("Top10 反馈类型及占比")
    for i, s in enumerate(shares[::-1]):
        ax.text(s + 0.1, i, f"{s}%", va="center", fontsize=9)
    ax.tick_params(labelsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return _save(fig, "top10")


def category_chart(per_product: list[dict]) -> str:
    """品类声量分布柱状图"""
    names = [p["product_title"][:12] for p in per_product]
    counts = [p["count"] for p in per_product]
    fig, ax = plt.subplots(figsize=(6, 3.4))
    ax.bar(names, counts, color="#2563EB")
    ax.set_title("品类声量分布")
    ax.tick_params(labelsize=9, rotation=20)
    for i, c in enumerate(counts):
        ax.text(i, c + max(counts) * 0.01, str(c), ha="center", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return _save(fig, "category")


def matrix_chart(points: list[dict]) -> str:
    """优先级矩阵散点：x=impact y=severity size=freq color=solvability"""
    fig, ax = plt.subplots(figsize=(6, 5))
    for p in points:
        size = max(20, (p.get("frequency") or 0) * 400)
        color = (p.get("solvability") or 0.5)
        ax.scatter(p.get("impact", 0.5), p.get("severity", 0.5), s=size,
                   c=[color], cmap="RdYlGn", vmin=0, vmax=1, alpha=0.85, edgecolors="#333", linewidths=0.5)
        ax.annotate(p.get("label", ""), (p.get("impact", 0.5), p.get("severity", 0.5)),
                    fontsize=8, ha="center", va="center")
    ax.set_xlabel("影响面")
    ax.set_ylabel("严重度")
    ax.set_title("优先级矩阵（气泡大小=频次，颜色=可解决性）")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return _save(fig, "matrix")

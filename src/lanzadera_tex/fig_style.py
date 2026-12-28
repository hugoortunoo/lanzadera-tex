# -*- coding: utf-8 -*-
"""
fig_style.py — Technical CAD-grayscale Matplotlib theme ("Lanzadera-Schuller 10pt").

Uses Computer Modern typography, print-safe technical grayscale tones
(#111111 / #4D4D4D / #8A8A8A / #EEEEEE), a single desaturated discipline accent,
line-style differentiation, engineering callout/band helpers, and SI axis formatters
so every plot remains 100% legible in B&W print.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any

import numpy as np

THEMES: dict[str, dict[str, str]] = {
    "hormigon":    {"accent": "#525960", "fill": "#E6E8EA", "soft": "#F6F7F8"},
    "geotecnia":   {"accent": "#66584E", "fill": "#EDEAE7", "soft": "#F8F7F5"},
    "hidraulica":  {"accent": "#445C6E", "fill": "#E5EBEF", "soft": "#F5F7F9"},
    "puertos":     {"accent": "#334457", "fill": "#E3E7EC", "soft": "#F4F6F8"},
    "ambiental":   {"accent": "#495E53", "fill": "#E6ECE9", "soft": "#F5F8F6"},
    "acero":       {"accent": "#485260", "fill": "#E6E8EC", "soft": "#F6F7F8"},
    "transporte":  {"accent": "#5C574E", "fill": "#EAE8E4", "soft": "#F7F6F4"},
    "urbanismo":   {"accent": "#6B534D", "fill": "#EEE9E7", "soft": "#F8F6F5"},
    "proyectos":   {"accent": "#614950", "fill": "#ECE7E9", "soft": "#F8F6F6"},
    "fisica":      {"accent": "#454D61", "fill": "#E6E8EE", "soft": "#F6F7F9"},
    "humanidades": {"accent": "#574F5C", "fill": "#EAE8EC", "soft": "#F7F6F8"},
    "ciruela":     {"accent": "#574F5C", "fill": "#EAE8EC", "soft": "#F7F6F8"},
    "neutro":      {"accent": "#404040", "fill": "#E8E8E8", "soft": "#F7F7F7"},
}

PALETTE: dict[str, str] = {
    "black": "#000000",
    "ink":   "#111111",
    "dark":  "#4D4D4D",
    "mid":   "#8A8A8A",
    "light": "#EEEEEE",
    "white": "#FFFFFF",
}

LINESTYLES: list[str] = ["-", "--", "-.", ":"]


def get_theme(tema: str = "neutro") -> dict[str, str]:
    """Return the combined grayscale palette and discipline accent dict."""
    t = THEMES.get(tema, THEMES["neutro"])
    return {**PALETTE, **t}


def apply_lanzadera_style(tema: str = "neutro", dpi: int = 300) -> dict[str, str]:
    """Configure Matplotlib rcParams for technical 10pt Computer Modern output."""
    import matplotlib as mpl

    c = get_theme(tema)
    mpl.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Computer Modern Roman", "CMU Serif", "Latin Modern Roman", "DejaVu Serif"],
        "mathtext.fontset": "cm",
        "font.size": 9.2,
        "axes.labelsize": 9.2,
        "axes.titlesize": 9.6,
        "axes.titleweight": "bold",
        "xtick.labelsize": 8.3,
        "ytick.labelsize": 8.3,
        "xtick.color": c["dark"],
        "ytick.color": c["dark"],
        "xtick.direction": "in",
        "ytick.direction": "in",
        "legend.fontsize": 8.2,
        "legend.frameon": True,
        "legend.facecolor": "white",
        "legend.edgecolor": c["ink"],
        "legend.framealpha": 0.96,
        "axes.edgecolor": c["ink"],
        "axes.linewidth": 0.8,
        "grid.color": "#CFCFCF",
        "grid.linewidth": 0.45,
        "grid.linestyle": ":",
        "axes.grid": True,
        "axes.axisbelow": True,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.dpi": dpi,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.06,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
    })
    return c


def apply_si_axis_formatter(ax: Any, axis: str = "both", decimals: int = 2, comma_decimal: bool = False) -> None:
    """Format tick labels cleanly using fixed decimal precision (dot or SI Spanish comma)."""
    from matplotlib.ticker import FuncFormatter

    def _fmt(val: float, _pos: int) -> str:
        text = f"{val:.{decimals}f}"
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        if text == "-0":
            text = "0"
        return text.replace(".", ",") if comma_decimal else text

    formatter = FuncFormatter(_fmt)
    if axis in {"x", "both"}:
        ax.xaxis.set_major_formatter(formatter)
    if axis in {"y", "both"}:
        ax.yaxis.set_major_formatter(formatter)


def annotate_extremum(
    ax: Any,
    x: float,
    y: float,
    label: str,
    offset: tuple[float, float] = (14.0, 14.0),
    tema: str = "neutro",
) -> None:
    """Add a high-contrast engineering callout marker and arrow to a key design point."""
    c = get_theme(tema)
    ax.scatter([x], [y], color=c["ink"], s=24, zorder=5)
    ax.annotate(
        label,
        xy=(x, y),
        xytext=offset,
        textcoords="offset points",
        fontsize=8.0,
        color=c["ink"],
        bbox={"boxstyle": "square,pad=0.22", "facecolor": "white", "edgecolor": c["ink"], "linewidth": 0.65},
        arrowprops={"arrowstyle": "->", "color": c["ink"], "lw": 0.8},
        zorder=6,
    )


def add_reference_band(
    ax: Any,
    low: float,
    high: float,
    label: str | None = None,
    orientation: str = "horizontal",
    tema: str = "neutro",
) -> None:
    """Shade an admissible/normative band cleanly with B&W-safe tinting."""
    c = get_theme(tema)
    kwargs = {"color": c["fill"], "alpha": 0.7, "zorder": 1, "label": label}
    if orientation == "vertical":
        ax.axvspan(low, high, **kwargs)
    else:
        ax.axhspan(low, high, **kwargs)


def apply_to_cad_module(cad_mod: Any, tema: str = "neutro", dpi: int = 300) -> dict[str, str]:
    """Retheme a CAD figure module to technical grayscale + single accent."""
    c = apply_lanzadera_style(tema, dpi=dpi)
    cad_mod.INK = c["ink"]
    cad_mod.SLATE = c["dark"]
    cad_mod.MUTED = c["mid"]
    cad_mod.GRID_COL = "#CFCFCF"
    cad_mod.CONC_FILL = c["light"]
    cad_mod.CONC_EDGE = c["ink"]
    cad_mod.SOIL_FILL = c["soft"]
    cad_mod.SAND_FILL = c["fill"]
    cad_mod.WATER_SURF = c["accent"]
    cad_mod.WATER_TOP = c["soft"]
    cad_mod.WATER_DEEP = c["fill"]
    cad_mod.ROCK_FILLS = ["#E5E5E5", "#CFCFCF", "#DADADA", "#C2C2C2"]
    cad_mod.BLUE_MAIN = c["accent"]
    cad_mod.TEAL_MAIN = c["dark"]
    cad_mod.RED_MAIN = "#2B2B2B"
    cad_mod.AMBER_MAIN = c["accent"]
    cad_mod.STEEL_COL = c["ink"]
    cad_mod.setup_textbook_style = lambda dpi=dpi: apply_lanzadera_style(tema, dpi=dpi)
    return c


def save_vector_fig(fig: Any, out_base: str | os.PathLike[str], also_png: bool = True, dpi: int = 300) -> tuple[Path, Path | None]:
    """Export a Matplotlib figure to lossless vector PDF and optional high-DPI PNG."""
    import matplotlib.pyplot as plt

    base = Path(out_base)
    base.parent.mkdir(parents=True, exist_ok=True)
    pdf_path = Path(f"{base}.pdf")
    fig.savefig(pdf_path)
    png_path: Path | None = None
    if also_png:
        png_path = Path(f"{base}.png")
        fig.savefig(png_path, dpi=dpi)
    plt.close(fig)
    return pdf_path, png_path


def convert_image_to_tech_gray(
    in_path: str | os.PathLike[str],
    out_path: str | os.PathLike[str],
    tema: str = "neutro",
    tint_strength: float = 0.08,
    contrast: float = 1.08,
) -> Path:
    """Convert a raster capture to high-contrast technical grayscale with subtle discipline tint."""
    from PIL import Image, ImageEnhance

    c = get_theme(tema)
    hex_ac = c["accent"].lstrip("#")
    ac_rgb = np.array([int(hex_ac[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32)

    img = Image.open(in_path).convert("L")
    img = ImageEnhance.Contrast(img).enhance(contrast)
    gray = np.asarray(img, dtype=np.float32) / 255.0
    mid_mask = 4.0 * gray * (1.0 - gray)
    rgb = np.stack([gray * 255.0] * 3, axis=-1)
    for ch in range(3):
        rgb[..., ch] = np.clip(
            rgb[..., ch] * (1.0 - tint_strength * mid_mask) + ac_rgb[ch] * (tint_strength * mid_mask),
            0,
            255,
        )
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb.astype(np.uint8), mode="RGB").save(out)
    return out


def generate_demo_figure(out_base: str | os.PathLike[str], tema: str = "hormigon", dpi: int = 300) -> tuple[Path, Path | None]:
    """Generate a two-panel structural mechanics demo figure (MCFT strut softening & angle)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    c = apply_lanzadera_style(tema, dpi=dpi)
    x = np.linspace(0, 0.015, 200)
    nu = 1.0 / (1.0 + 110.0 * x)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 2.8))
    ax1.plot(x * 1000, nu, color=c["ink"], lw=1.6, ls="-", label=r"MCFT: $\nu = (1+110\varepsilon_{c1})^{-1}$")
    ax1.axhline(0.40, color=c["accent"], lw=1.2, ls="--", label=r"Simplified $\nu = 0.40$")
    ax1.fill_between(x * 1000, 0.40, nu, where=(nu >= 0.40), color=c["fill"], alpha=0.8)
    ax1.set_xlabel(r"$\varepsilon_{c1d}\;(\times 10^{-3})$")
    ax1.set_ylabel(r"Softening factor $\nu$")
    ax1.set_title("(a) MCFT strut softening")
    ax1.legend(frameon=True, edgecolor=c["ink"], framealpha=1.0)

    theta = np.linspace(20, 70, 200)
    rad = np.deg2rad(theta)
    factor = np.tan(rad) + 1.0 / np.tan(rad)
    add_reference_band(ax2, 21.8, 45.0, label="EC2 strut range", orientation="vertical", tema=tema)
    ax2.plot(theta, factor, color=c["ink"], lw=1.6, ls="-", label=r"$\sigma_{c2}/|\tau| = \tan\theta + \cot\theta$")
    annotate_extremum(ax2, 45.0, 2.0, r"Min $(45^\circ,\; 2.0)$", offset=(8.0, 18.0), tema=tema)
    ax2.set_xlabel(r"Strut angle $\theta\;(^\circ)$")
    ax2.set_ylabel(r"$\sigma_{c2}/|\tau|$")
    ax2.set_title("(b) Compression strut demand")
    ax2.legend(frameon=True, edgecolor=c["ink"], framealpha=1.0)
    apply_si_axis_formatter(ax1, axis="y", decimals=2)
    apply_si_axis_formatter(ax2, axis="y", decimals=1)
    fig.tight_layout()
    return save_vector_fig(fig, out_base, also_png=True, dpi=dpi)


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate a sample Lanzadera-Schuller vector engineering figure.")
    ap.add_argument("--tema", default="hormigon", choices=sorted(THEMES), help="Discipline theme")
    ap.add_argument("--out", default="demo_fig_lanzadera", help="Output base path (without extension)")
    ap.add_argument("--dpi", type=int, default=300, help="PNG resolution in DPI")
    args = ap.parse_args()
    pdf_path, png_path = generate_demo_figure(args.out, tema=args.tema, dpi=args.dpi)
    print(f"[OK] Generated {pdf_path} and {png_path}")


if __name__ == "__main__":
    main()

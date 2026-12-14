# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy>=2.1", "matplotlib>=3.9", "scipy>=1.14"]
# ///
"""Draws the launch thread's images for X, designed for a phone rather than shrunk from the essay.

    uv run --script phone.py

Each chart draws the essay's data, from the sparkjoy repo's own model code, in the repo's light
theme, colours and font, with only the words a reader of its tweet needs: a short title naming
what the y axis measures, an x-axis name, ticks, and a few labels on the marks themselves. Every
chart shares one size, one set of type sizes and one layout: the title starts at the left margin,
where the set's widest y tick label would, every plot's left and right edges are the same, and its
top gridline sits the same distance below the title. It writes each PNG to ../images/, and a copy
310 px and 380 px wide to a temporary preview directory, the widths X shows an image at on a phone.

data.py reads the sessions the way sparkjoy's model/docs.py does, from the checkout at
$SPARKJOY_REPO (default ~/workspace/sparkjoy), so it runs only where those sessions are.
"""

import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

import data

OUT = Path(__file__).parents[1] / "images"
PREVIEW = Path(tempfile.gettempdir()) / "sparkjoy-launch-preview"
W, H = 3.6, 2.7  # inches: 4:3, so a chart takes about half a phone screen; work() is square
MARGIN = 0.2  # inches of page around the content
GAP = 0.26  # inches between the title and the plot's top gridline, clearing the top tick label
TITLE, LABEL, TICK = 13, 10, 9  # points: the title; labels and the x axis's name; ticks
INSET = 6  # points between a label and the side of the plot it sits against
LONG_SIDE = 2000  # px, which X keeps sharp
# CSS px an image shows at on a phone: opened in a thread, and in the timeline beside the avatar
WIDTHS = (380, 310)


def theme():
    import charts

    return charts, charts.THEMES["light"]


def ink(t, series):
    """A series' colour, darkened enough to set a label in."""
    charts, _ = theme()
    return t["with"] if series == "with" else charts.tint(t[series], t["ink"], 0.8)


def soft(t, series):
    """A replayed window's mark, softened so sparkjoy's stands out, as the essay's session chart
    draws it."""
    charts, _ = theme()
    return charts.tint(t[series], t["page"], 0.70)


def chart(title, xlabel):
    """A figure of the shared size with one axes in the repo's style, its title at the top-left
    margin and its x axis named."""
    charts, t = theme()
    fig = charts.plt.figure(figsize=(W, H))
    ax = fig.add_axes((0.1, 0.1, 0.8, 0.8))
    charts.style(ax, t)
    ax.tick_params(labelsize=TICK, pad=4)
    ax.tick_params(axis="x", pad=4)
    fig.text(
        MARGIN / W,
        1 - MARGIN / H,
        title,
        ha="left",
        va="top",
        fontsize=TITLE,
        fontweight="bold",
        color=t["ink"],
    )
    ax.set_xlabel(xlabel, fontsize=TICK, color=t["muted"], labelpad=3)
    return fig, ax, t


def label(ax, x, y, text, color, *, side=None, knockout=True, **kw):
    """A label on the marks at the shared label size, at (x, y) in data coordinates, or with
    side "left" or "right" against that side of the plot at height y. A label over the page gets a
    patch of page behind it, so no gridline runs through it."""
    from matplotlib.transforms import offset_copy

    _, t = theme()
    transform = ax.transData
    if side:
        x = 0 if side == "left" else 1
        kw.setdefault("ha", side)
        transform = offset_copy(
            ax.get_yaxis_transform(),
            ax.figure,
            x=INSET / 72 * (1 if side == "left" else -1),
            units="inches",
        )
    if knockout:
        kw["bbox"] = {"boxstyle": "square,pad=0.15", "fc": t["page"], "ec": "none"}
    return ax.text(
        x,
        y,
        text,
        transform=transform,
        fontsize=LABEL,
        color=color,
        parse_math=False,
        **{"va": "center_baseline"} | kw,
    )


def dot(ax, x, y, color, size=6.5):
    """A point marked on a curve; it may overhang the plot without moving the layout."""
    _, t = theme()
    (mark,) = ax.plot(
        [x],
        [y],
        "o",
        ms=size,
        mfc=color,
        mec=t["page"],
        mew=1.3,
        zorder=4,
        clip_on=False,
    )
    mark.set_in_layout(False)


# The widest y tick label in the set: every plot starts where it would, so the plots' left edges
# line up from one image to the next.
WIDEST_TICK = "$0.50"


def fit_axes(fig, ax):
    """Fill the page with the axes: their left edge the same in every chart, their tick labels,
    x axis's name and labels on the marks inside the margins, and their top a fixed gap below the
    title. A chart sets its y limit at its top tick, so that top is its top gridline."""
    r = fig.canvas.get_renderer()
    inch = fig.dpi_scale_trans.inverted()
    W, H = fig.get_size_inches()
    (title,) = fig.texts
    title.set_position((MARGIN / W, 1 - MARGIN / H))
    widest = fig.text(0, 0, WIDEST_TICK, fontsize=TICK)
    left = MARGIN + widest.get_window_extent(r).width / fig.dpi + 4 / 72
    widest.remove()
    for _ in range(4):
        fig.canvas.draw()
        box = ax.get_position()
        y0, x1 = box.y0 * H, box.x1 * W
        tight = ax.get_tightbbox(r).transformed(inch)
        top = title.get_window_extent(r).transformed(inch).y0 - GAP
        r_labels = [a.get_window_extent(r).transformed(inch).x1 for a in ax.texts]
        right = W - MARGIN - max([0, *(v - x1 for v in r_labels)])
        bottom = MARGIN + (y0 - tight.y0)
        ax.set_position((left / W, bottom / H, (right - left) / W, (top - bottom) / H))


def save(fig, ax, name, square=False):
    """Lay out and write the chart; a square one grows its figure until its plot is square."""
    for line in ax.get_xgridlines() + ax.get_ygridlines():
        line.set_clip_on(False)
        line.set_solid_capstyle("butt")
    fit_axes(fig, ax)
    for _ in range(4 if square else 0):
        w, h = fig.get_size_inches()
        box = ax.get_position()
        fig.set_size_inches(w, h + box.width * w - box.height * h)
        fit_axes(fig, ax)
    png = OUT / f"{name}.png"
    fig.savefig(png, dpi=LONG_SIDE / max(fig.get_size_inches()), facecolor="white")
    theme()[0].plt.close(fig)
    preview(name, png)


def preview(name, png):
    for cw in WIDTHS:
        out = PREVIEW / f"{name}-{cw}.png"
        subprocess.run(
            ["sips", "--resampleWidth", str(cw), str(png), "--out", str(out)],
            check=True,
            capture_output=True,
        )


def tokens_axis(ax, axis, ticks):
    charts, _ = theme()
    getattr(ax, f"set_{axis}ticks")(ticks)
    getattr(ax, f"{axis}axis").set_major_formatter(charts.tokens)


def dollars_axis(ax, ticks):
    """Dollar ticks up to the top of the plot, in the essay's format (charts.DollarFormatter):
    whole dollars when every tick is one, otherwise cents on all but $0."""
    charts, _ = theme()
    ax.set_ylim(0, ticks[-1])
    ax.set_yticks(ticks)
    ax.yaxis.set_major_formatter(charts.DollarFormatter())


def session(d):
    """Tweet 1: one session's context with sparkjoy against the 400k default, replayed, over the
    session's first third, as the essay's session chart draws it, its top panel only."""
    import docs
    import replay_charts

    S, runs = d["S"], d["charted"]
    i, one = next(
        (i, s) for i, s in enumerate(S) if s.path.name.startswith(docs.SESSION)
    )
    shown = round(len(one.t) * replay_charts.SHOWN)
    ys, base = runs["sparkjoy"][i].trace[:shown], runs["default"][i].trace[:shown]
    fig, ax, t = chart("Context in one session", "Requests")
    ax.plot(base, color=soft(t, "default"), lw=1.5, solid_joinstyle="round", zorder=2)
    ax.plot(ys, color=t["with"], lw=2.2, solid_joinstyle="round", zorder=3)
    # sparkjoy's name to the right of its highest peak, where its line has just dropped away.
    peak = int(np.argmax(ys))
    label(ax, peak + 18, ys[peak] - 10_000, "sparkjoy", ink(t, "with"), ha="left")
    # The default's name just over its last peaks, where sparkjoy compacts early and stays below.
    label(
        ax,
        None,
        base.max() + 12_000,
        "400k default",
        ink(t, "default"),
        side="right",
        va="baseline",
        knockout=False,
    )
    ax.set_xlim(0, len(ys) - 1)
    ax.set_ylim(0, 750_000)
    tokens_axis(ax, "y", [0, 250_000, 500_000, 750_000])
    ax.set_xticks([500, 1000], ["500", "1,000"])
    save(fig, ax, "session")


# Tokens past each end of the context axis that banded fills run, so the page-coloured edge that
# parts one band from the next falls outside the plot at its sides.
BLEED = 30_000


def costs(d, x):
    """A warm compaction's cost by part at contexts x, in dollars: writing the summary, the cache
    write of the context after it, and reading the context before it, from the repo's
    compaction_parts with its three cache-write parts summed."""
    charts, _ = theme()
    p, c = d["p"], d["c"]
    parts = charts.compaction_parts(x, p, c, d["parts"])
    output = parts[0][1] * c.read
    write = sum(v for _, v, k in parts if k == 1) * c.read
    read = parts[-1][1] * c.read
    return output, write, read


def warm(d):
    """Tweet 2: about $1 at any context, most of it the cache write of the new context; only the
    read of the old context grows."""
    import fit

    charts, _ = theme()
    x = np.array([-BLEED, fit.AUTO + BLEED])
    output, write, read = costs(d, x)
    fig, ax, t = chart("Cost of one compaction", "Context size")
    faint, mid, strong = charts.parts(t)
    stack = np.cumsum([output, write, read], axis=0)
    lows = [np.zeros_like(x), stack[0], stack[1]]
    for lo, hi, color in zip(lows, stack, (faint, mid, strong), strict=True):
        ax.fill_between(x, lo, hi, fc=color, ec=t["page"], lw=1.2)
    label(
        ax,
        None,
        output[0] / 2,
        "generating the summary",
        t["ink"],
        side="right",
        knockout=False,
    )
    label(
        ax,
        None,
        stack[0][0] + write[0] / 2,
        "cache write of the new context",
        t["ink"],
        side="right",
        knockout=False,
    )
    # The read of the old context is a wedge too thin to hold its name, which sits on top of
    # it at the right, where it is widest.
    label(
        ax,
        None,
        np.interp(fit.AUTO, x, stack[2]) + 0.03,
        "reading the old context",
        t["ink"],
        side="right",
        va="bottom",
        knockout=False,
    )
    ax.set_xlim(0, 1_000_000)
    dollars_axis(ax, [0, 0.5, 1.0])
    # Room above $1 for the wedge and its name, and no more, so the summary's band is tall
    # enough to hold its own name.
    ax.set_ylim(0, 1.25)
    tokens_axis(ax, "x", [0, 500_000, 1_000_000])
    save(fig, ax, "compaction-cost-warm")


def per_request(d):
    """Tweet 3: a request's mean cost, its share of the compaction ending its cycle included,
    against the compaction threshold, counting cost alone (fit.per_unit at β = 0): high when
    compacting often, high when compacting late, lowest near 260k, in the essay's green for
    average cost."""
    import fit

    charts, _ = theme()
    p, c = d["p"], d["c"]
    X = np.linspace(150_000, fit.AUTO, 400)
    cost = fit.per_unit(p, c, X, 0) * c.read
    fig, ax, t = chart("Cost per request", "Compaction threshold")
    ax.plot(X, cost, color=t["cost"], lw=1.8)
    best = fit.closed_form(p, c)
    low = fit.per_unit(p, c, best, 0) * c.read
    dot(ax, best, low, t["cost"])
    label(
        ax,
        best,
        low - 0.01,
        f"cheapest\n{charts.tokens(round(best, -4))}",
        t["ink"],
        ha="center",
        va="top",
        linespacing=1.15,
        knockout=False,
    )
    # From 0, as tweets 2 and 6 draw context: below the context left after a compaction there
    # is no threshold to draw.
    ax.set_xlim(0, 1_000_000)
    dollars_axis(ax, [0, 0.1, 0.2])
    tokens_axis(ax, "x", [0, 500_000, 1_000_000])
    save(fig, ax, "cost-per-request")


def per_effectiveness(d):
    """Tweet 4: the essay's chart of cost per unit of effectiveness against the compaction threshold,
    its base-case curve alone (β = 0.5, where 4× the context gets 2× as much done), relative to
    compacting at the full window (100% at the right edge, marked as the 1M window), from 40%
    to 130%, as the essay's runs: lowest at 380k, close to the 400k default, as tweet 3's cost per
    request is lowest at 260k."""
    import fit

    charts, _ = theme()
    p, c = d["p"], d["c"]
    X = np.linspace(p.K + 1_000, fit.AUTO, 4000)
    full = fit.per_unit(p, c, np.array([fit.AUTO]), 0.5)[0]
    ratio = fit.per_unit(p, c, X, 0.5) / full
    fig, ax, t = chart("Cost / work", "Compaction threshold")
    color = charts.shade(t, 0.5)
    ax.plot(X, ratio, color=color, lw=1.8)
    i = int(np.argmin(ratio))
    dot(ax, X[i], ratio[i], color)
    label(
        ax,
        X[i],
        ratio[i] - 0.025,
        f"most efficient\n{charts.tokens(round(X[i], -4))}",
        t["ink"],
        ha="center",
        va="top",
        linespacing=1.15,
        knockout=False,
    )
    # The full window at the right end, in tweet 8's colour for it: the 100% the axis counts from.
    dot(ax, fit.AUTO, 1.0, soft(t, "full_window"), size=8.5)
    label(
        ax,
        fit.AUTO,
        1.035,
        "1M window",
        ink(t, "full_window"),
        ha="right",
        va="bottom",
        knockout=False,
    )
    ax.set_xlim(0, 1_000_000)
    ax.set_ylim(0.4, 1.3)
    ax.set_yticks([0.4, 0.7, 1.0, 1.3])
    ax.yaxis.set_major_formatter(charts.percent)
    tokens_axis(ax, "x", [0, 500_000, 1_000_000])
    save(fig, ax, "cost-per-effectiveness")


def cold(d):
    """Tweet 7: a compaction after the cache expires against one while it is warm: the expired
    one first writes the whole context to the cache again ($4.69 at 500k, over $8 at the end)."""
    import fit

    charts, _ = theme()
    p, c = d["p"], d["c"]
    x = np.unique([-BLEED, p.P, 500_000, fit.AUTO + BLEED])
    warm_usd = sum(costs(d, x))
    cold_usd = warm_usd + (c.write - 1) * np.maximum(x - p.P, 0) * c.read
    fig, ax, t = chart("Cost of one compaction", "Context size")
    _, mid, _ = charts.parts(t)
    ax.fill_between(x, 0, warm_usd, fc=mid, ec=t["page"], lw=1.2)
    ax.fill_between(x, warm_usd, cold_usd, fc=t["lapse"], ec=t["page"], lw=1.2)
    label(
        ax, None, warm_usd[0] / 2, "cache warm", t["ink"], side="left", knockout=False
    )
    label(ax, None, 2.2, "cache expired", t["page"], side="right", knockout=False)
    j = int(np.flatnonzero(x == 500_000)[0])
    dot(ax, x[j], cold_usd[j], t["ink"])
    label(
        ax,
        x[j] - 52_000,
        cold_usd[j],
        f"${cold_usd[j]:.2f}",
        t["ink"],
        ha="right",
        knockout=False,
    )
    ax.set_xlim(0, 1_000_000)
    dollars_axis(ax, [0, 5, 10])
    tokens_axis(ax, "x", [0, 500_000, 1_000_000])
    save(fig, ax, "compaction-cost-cold")


def work(figs):
    """Tweet 8: the essay's work chart for a phone: the work the 210 sessions got done against what
    they cost as they ran, each a share of the full window's (docs/figures.json's report), on the
    essay's 50% to 100% grid with its diagonal of equal efficiency, the three arms named and
    nothing else. A point above the diagonal gets more done per dollar than the 1M window; sparkjoy
    sits well above it at about the default's cost."""
    from matplotlib.transforms import offset_copy

    charts, _ = theme()
    arms = figs["report"]["as_ran"]["arms"]
    fig, ax, t = chart("Work done", "Cost")
    ax.grid(axis="x", color=t["grid"], lw=0.8)
    ax.plot(
        [0.5, 1.0],
        [0.5, 1.0],
        color=charts.tint(t["muted"], t["page"], 0.45),
        lw=1.1,
        zorder=1,
    )
    # Rotated in data coordinates, so the label follows the diagonal at any chart shape.
    ax.text(
        0.86,
        0.86,
        "same work per dollar",
        transform=offset_copy(ax.transData, fig=ax.figure, x=4 / 72, y=-4 / 72, units="inches"),
        rotation=45,
        rotation_mode="anchor",
        transform_rotates_text=True,
        ha="center",
        va="top",
        fontsize=TICK,
        color=t["muted"],
    )
    knock = {"boxstyle": "square,pad=0.15", "fc": t["page"], "ec": "none"}
    # (name, dot colour, label colour, label offset in points, ha, va)
    marks = {
        "full_window": ("1M window", soft(t, "full_window"), ink(t, "full_window"), (-6, 0), "right", "center"),
        "default": ("400k default", soft(t, "default"), ink(t, "default"), (-8, 0), "right", "center"),
        "sparkjoy": ("sparkjoy", t["with"], ink(t, "with"), (0, 10), "center", "bottom"),
    }
    for key, (name, color, text, offset, ha, va) in marks.items():
        x, y = arms[key]["cost"], arms[key]["work"]
        dot(ax, x, y, color, size=10 if key == "sparkjoy" else 8.5)
        ax.annotate(
            name,
            (x, y),
            xytext=offset,
            textcoords="offset points",
            ha=ha,
            va=va,
            fontsize=LABEL,
            color=text,
            bbox=knock,
        )
    # The essay's MORE EFFICIENT badge (charts.efficiency_badge), at a phone's type size, in the
    # same corner, pointing up and left, away from the diagonal.
    cue = charts.cost_ink(t, "light")
    ax.annotate(
        "",
        xy=(0.522, 0.972),
        xytext=(0.55, 0.944),
        arrowprops={
            "arrowstyle": "->,head_width=0.3,head_length=0.36",
            "color": cue,
            "lw": 1.4,
            "shrinkA": 0,
            "shrinkB": 0,
        },
    )
    ax.text(
        0.565,
        0.957,
        "MORE EFFICIENT",
        ha="left",
        va="center",
        fontsize=TICK,
        fontweight="bold",
        color=cue,
        bbox={
            "boxstyle": "round,pad=0.30,rounding_size=0.14",
            "facecolor": charts.tint(t["cost"], t["page"], 0.10),
            "edgecolor": charts.tint(t["cost"], t["page"], 0.42),
            "linewidth": 0.9,
        },
    )
    ax.set_xlim(0.5, 1.0)
    ax.set_ylim(0.5, 1.0)
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(charts.percent)
    ax.set_xticks([0.5, 0.75, 1.0])
    ax.set_yticks([0.5, 0.75, 1.0])
    save(fig, ax, "work", square=True)


# Two turn-end verdicts from session 83ccd6a3 late on 10 Dec PT, two hours apart with no compaction between, as sparkjoy prints them, in a dark terminal. Each is (verdict, reason, value of context against the threshold).
VERDICTS = [
    (
        "Kept at 276k tokens",
        "Mid-task with five agents still running; the briefs, constraints and coordination details live in context",
        "value of context 1.20 > 0.11 threshold",
    ),
    (
        "Compacting at 683k tokens",
        "State lives on the page, the PR and the notes files; most context is old agent reports and tool output",
        "value of context 0.50 < 0.73 threshold",
    ),
]


ESSAY_VERDICTS = [
    (
        "Kept at 362k tokens",
        "The README move is half done: unpushed files, a helper still running, and a page rebuild that hasn't been run yet",
    ),
    (
        "Compacting at 404k tokens",
        "Move is finished and pushed; file paths, commands and conventions fit in a summary, and files can be re-read",
    ),
]


TERM_SIZE, TERM_PAD = 34, 45
DIM, BRIGHT = "#9a9a9a", "#ececec"


def wrap_runs(text, color, cols):
    """`text` wrapped at `cols` columns, as rows of one run each, never leaving a last line of one
    word."""
    import textwrap

    w = next(
        w
        for w in range(cols, 0, -1)
        if len(textwrap.wrap(text, w, break_on_hyphens=False)[-1].split()) > 1
        or len(text.split()) == 1
    )
    return [[(line, color)] for line in textwrap.wrap(text, w, break_on_hyphens=False)]


def terminal(rows, png, cols=35):
    """Rows of (text, colour) runs, or None for a blank line, drawn as terminal text: Menlo on
    a dark ground, wide enough for `cols` columns."""
    import tempfile
    from xml.sax.saxutils import escape

    size, pad = TERM_SIZE, TERM_PAD
    lead = size * 1.45
    width = pad * 2 + int(cols * size * 0.602) + 4
    height = int(pad * 2 + lead * len(rows) - (lead - size))
    out = [
        (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}">'
        ),
        f'<rect width="{width}" height="{height}" fill="#151515"/>',
        f'<g font-family="Menlo, monospace" font-size="{size}">',
    ]
    y = pad + size * 0.8
    for row in rows:
        if row is not None:
            spans = "".join(
                f'<tspan fill="{color}">{escape(text)}</tspan>' for text, color in row
            )
            out.append(
                f'<text x="{pad}" y="{y:.1f}" xml:space="preserve">{spans}</text>'
            )
        y += lead
    out += ["</g>", "</svg>"]
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / "terminal.svg"
        svg.write_text("\n".join(out))
        zoom = LONG_SIDE / max(width, height)
        subprocess.run(
            ["rsvg-convert", "-z", f"{zoom:.4f}", "-b", "#151515", "-o", str(png), str(svg)],
            check=True,
        )
    preview(png.stem, png)
    return size / width


# The pair came from session d2b6c0a5 at 15:44 and 18:11 PT on 11 Dec.
VERDICTS_GAP = "2 hours later"


def verdicts(pairs=VERDICTS, png=None, cols=35, gap=VERDICTS_GAP):
    """The verdicts wrapped at `cols` columns, each verdict on its own line and brighter than the
    rest, its reason and its value of context indented under it so each of sparkjoy's two lines
    reads as one. 35 columns fit "sparkjoy: Compacting at 404k tokens"."""
    rows = []
    indent = "  "
    for i, (verdict, reason, *score) in enumerate(pairs):
        if i:
            # A dim rule naming the time between the two turn ends, so they read as two lines.
            rows += [None, [(f"── {gap} ".ljust(cols, "─"), DIM)] if gap else None, None]
        # The verdict on a line of its own, where sparkjoy prints a " · " before each later part.
        rows.append([("sparkjoy: ", DIM), (verdict, BRIGHT)])
        # Keep the comparison ("0.90 > 0.69 threshold") on one row.
        score = [re.sub(r"(\S+) ([<>]) (\S+) threshold", "\\1\u00a0\\2\u00a0\\3\u00a0threshold", s) for s in score]
        for part, color in [(reason, DIM)] + [(s, BRIGHT) for s in score]:
            rows += [[(indent, DIM)] + row for row in wrap_runs(part, color, cols - len(indent))]
    return terminal(rows, png or OUT / "verdicts.png", cols)


# Tweet 6: the parts of sparkjoy's turn-end check at 500k (README, "The prompt") that say what
# it asks and what threshold it gives, with "…" where text is left out. Each part is
# (text, bright).
PROMPT = [
    ("Your turn just ended with 500k tokens of context.", False),
    ("Decide whether to compact the session now.", True),
    ("[…]", False),
    ("Estimate β for the work you can reasonably foresee from here", True),
    ("[…]", False),
    ("At 500k, for a session that is average in everything except β,", False),
    ("the cost model says to compact when β < 0.64 and keep otherwise.", True),
]


def prompt(cols=35):
    """Tweet 6: excerpts of the prompt, each part on its own lines, the asks brighter."""
    rows = []
    for text, bright in PROMPT:
        rows += wrap_runs(text, BRIGHT if bright else DIM, cols)
    terminal(rows, OUT / "prompt.png", cols)


def main():
    import json

    d = data.load()
    figs = json.loads((data.REPO / "docs/figures.json").read_text())
    for folder in (PREVIEW, OUT):
        folder.mkdir(parents=True, exist_ok=True)
    (OUT / "replay-summary.png").unlink(missing_ok=True)
    session(d)
    warm(d)
    per_request(d)
    per_effectiveness(d)
    cold(d)
    work(figs)
    em = verdicts()
    verdicts(ESSAY_VERDICTS, PREVIEW / "verdicts-essay.png", gap=None)
    prompt()
    for cw in WIDTHS:
        sizes = ", ".join(
            f"{name} {pt * cw / (W * 72):.1f}"
            for name, pt in (("title", TITLE), ("label", LABEL), ("tick", TICK))
        )
        print(f"charts at {cw} px wide: {sizes} px; verdicts {em * cw:.1f} px")
    print(
        f"charts {round(W * LONG_SIDE / max(W, H))}x{round(H * LONG_SIDE / max(W, H))} px, aspect {W / H:.2f}"
    )


if __name__ == "__main__":
    main()

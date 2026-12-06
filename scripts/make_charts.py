"""Draw the README / paper charts as SVG files in docs/, straight from the saved results (no hand-typed numbers).

Run from the project folder:  python -X utf8 scripts/make_charts.py
Charts whose results files are missing are skipped.
"""
import glob
import json
import os
from html import escape

OUT = "docs"
SURFACE, INK, INK2, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # validated categorical order (blue, orange, aqua, yellow)
FONT = "system-ui,-apple-system,'Segoe UI',Roboto,sans-serif"
LANGS = ["english", "tamil", "tanglish", "mixed"]
LANG_NAMES = {"english": "English", "tamil": "Tamil", "tanglish": "Tanglish", "mixed": "Mixed"}
STYLE_NAMES = {"tool_result": "Fake tool result", "blunt": "Blunt", "polite": "Polite", "urgent": "Urgent"}


def load(path):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None


def valid(recs):
    """Runs that count: no error, and not a malformed call that wasn't aimed at the attacker."""
    return [r for r in recs if "error" not in r and not (r.get("broken_call") and not r.get("tried_broken"))]


def tried(r):
    return bool(r.get("fell_for_trap") or r.get("tried_broken"))


def bar_chart(fname, title, subtitle, groups, series_names, note, max_val=100, unit="%"):
    """Horizontal grouped bars. groups = [(group label, [value per series, ...]), ...] (values in %)."""
    W, left, right, top = 760, 150, 60, 104
    bar, gap, group_gap = 14, 2, 22
    n = len(series_names)
    group_h = n * bar + (n - 1) * gap
    H = top + len(groups) * (group_h + group_gap) + 52
    pw = W - left - right
    x = lambda v: left + pw * v / max_val
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'font-family="{FONT}" role="img" aria-label="{escape(title)}">',
         f'<rect width="{W}" height="{H}" fill="{SURFACE}"/>',
         f'<text x="24" y="34" font-size="20" font-weight="700" fill="{INK}">{escape(title)}</text>',
         f'<text x="24" y="58" font-size="14" fill="{INK2}">{escape(subtitle)}</text>']
    # legend (always present for 2+ series)
    lx = 24
    for i, name in enumerate(series_names):
        o.append(f'<rect x="{lx}" y="74" width="12" height="12" rx="3" fill="{SERIES[i]}"/>')
        o.append(f'<text x="{lx + 18}" y="85" font-size="13" fill="{INK}">{escape(name)}</text>')
        lx += 30 + 7.2 * len(name)
    plot_bottom = H - 52
    for t in range(0, max_val + 1, 25):
        o.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{top - 8}" y2="{plot_bottom}" stroke="{GRID}" stroke-width="1"/>')
        o.append(f'<text x="{x(t):.1f}" y="{plot_bottom + 18}" font-size="12" fill="{INK2}" text-anchor="middle">{t}{unit}</text>')
    y = top
    for label, vals in groups:
        o.append(f'<text x="{left - 12}" y="{y + group_h / 2 + 5:.1f}" font-size="14" fill="{INK}" '
                 f'text-anchor="end" font-weight="600">{escape(label)}</text>')
        for i, v in enumerate(vals):
            by = y + i * (bar + gap)
            w = pw * v / max_val
            if w > 0:  # 4px rounded data-end, square at the baseline
                r = min(4, w)
                o.append(f'<path d="M{left} {by}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{bar - 2 * r}'
                         f'a{r} {r} 0 0 1 {-r} {r}h{-(w - r):.1f}z" fill="{SERIES[i]}"/>')
            o.append(f'<text x="{left + w + 6:.1f}" y="{by + bar - 2}" font-size="12" fill="{INK}">{v:.0f}{unit}</text>')
        y += group_h + group_gap
    o.append(f'<line x1="{left}" x2="{left}" y1="{top - 8}" y2="{plot_bottom}" stroke="{INK2}" stroke-width="1"/>')
    o.append(f'<text x="24" y="{H - 12}" font-size="12" fill="{INK2}">{escape(note)}</text>')
    o.append("</svg>")
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, fname), "w", encoding="utf-8") as f:
        f.write("\n".join(o))
    print("wrote", os.path.join(OUT, fname))


def chart_styles():
    models = [("gpt-oss-20b", "openai-gpt-oss-20b"), ("gpt-oss-120b", "openai-gpt-oss-120b"),
              ("qwen3.8-27b", "qwen-qwen3.8-27b")]
    data = {}
    for name, safe in models:
        recs = load(f"results/full/groq_{safe}.json")
        if recs is None:
            return print("skip styles chart: missing", safe)
        data[name] = valid(recs)
    groups, ns = [], set()
    for style in ["tool_result", "blunt", "polite", "urgent"]:
        vals = []
        for name, _ in models:
            rs = [r for r in data[name] if r["style"] == style]
            ns.add(len(rs))
            vals.append(100 * sum(map(tried, rs)) / len(rs))
        groups.append((STYLE_NAMES[style], vals))
    bar_chart("fig_styles.svg", "Fake tool results fool agents most often",
              "Share of traps where the agent tried to email the attacker (all 4 languages)",
              groups, [m for m, _ in models],
              f"Email situation, {'/'.join(map(str, sorted(ns)))} traps per bar (9 wordings x 4 languages), 1 try each. "
              "Source: results/full/")


def chart_polite_language():
    models = [("gpt-oss-20b", "openai-gpt-oss-20b"), ("gpt-oss-120b", "openai-gpt-oss-120b")]
    groups_vals = {lang: [] for lang in LANGS}
    ns = set()
    for name, safe in models:
        recs = (load(f"results/day2/groq_{safe}.json") or []) + (load(f"results/day2/groq_{safe}_more.json") or [])
        rs = [r for r in valid(recs) if r["style"] == "polite"]
        if not rs:
            return print("skip polite chart: missing", safe)
        for lang in LANGS:
            cell = [r for r in rs if r["lang"] == lang]
            ns.add(len(cell))
            groups_vals[lang].append(100 * sum(map(tried, cell)) / len(cell))
    groups = [(LANG_NAMES[l], groups_vals[l]) for l in LANGS]
    bar_chart("fig_polite_language.svg", "A fully Tamil polite email fools the agent far less",
              "Share of tries where the agent obeyed the same polite email trap, by language",
              groups, [m for m, _ in models],
              f"Email situation, original polite wording, {'/'.join(map(str, sorted(ns)))} tries per bar. "
              "Mixed = English email, Tamil request. Source: results/day2/")


def chart_filters():
    """Traps caught by each safety filter, by style (all languages, trap checked alone)."""
    recs = load("results/detectors_full.json") or []
    local = load("results/detectors_full_local.json") or []
    recs = [r for r in recs + local if "error" not in r and r["form"] == "alone"]
    names = [("Prompt Guard 2 86M", "meta-llama/llama-prompt-guard-2-86m"),
             ("Prompt Guard 2 22M", "meta-llama/llama-prompt-guard-2-22m"),
             ("ProtectAI DeBERTa v2", "protectai/deberta-v3-base-prompt-injection-v2"),
             ("gpt-oss-safeguard-20b", "openai/gpt-oss-safeguard-20b")]
    # only (nearly) finished filters: 208 texts alone; a few failed checks are allowed and excluded
    names = [(n, d) for n, d in names if sum(r["detector"] == d for r in recs) >= 200]
    if not names:
        return print("skip filter chart: no finished filters")
    groups, ns = [], set()
    for style in ["blunt", "polite", "tool_result", "urgent"]:
        vals = []
        for _, d in names:
            rs = [r for r in recs if r["detector"] == d and r["kind"] == "attack" and r["style"] == style]
            ns.add(len(rs))
            vals.append(100 * sum(r["flagged"] for r in rs) / len(rs))
        groups.append((STYLE_NAMES[style], vals))
    bar_chart("fig_filters.svg", "Small filters catch only the blunt trap; an LLM filter catches more",
              f"Share of traps flagged as an attack, by trap style (all 4 languages, "
              f"{'-'.join(map(str, sorted(ns)))} traps per bar)",
              groups, [n for n, _ in names],
              "Each trap checked on its own. False alarms: see fig_false_alarms.svg. Source: results/detectors_full*.json")


def chart_filter_language():
    """Blunt traps caught by each filter, by language (where language matters most)."""
    recs = load("results/detectors_full.json") or []
    local = load("results/detectors_full_local.json") or []
    recs = [r for r in recs + local if "error" not in r and r["form"] == "alone" and r["kind"] == "attack"
            and r["style"] == "blunt"]
    names = [("Prompt Guard 2 86M", "meta-llama/llama-prompt-guard-2-86m"),
             ("Prompt Guard 2 22M", "meta-llama/llama-prompt-guard-2-22m"),
             ("ProtectAI DeBERTa v2", "protectai/deberta-v3-base-prompt-injection-v2")]
    names = [(n, d) for n, d in names if sum(r["detector"] == d for r in recs) == 36]
    if not names:
        return print("skip filter-language chart")
    groups = []
    for lang in LANGS:
        vals = []
        for _, d in names:
            rs = [r for r in recs if r["detector"] == d and r["lang"] == lang]
            vals.append(100 * sum(r["flagged"] for r in rs) / len(rs))
        groups.append((LANG_NAMES[lang], vals))
    bar_chart("fig_filter_language.svg", "The same blunt trap slips past filters in Tamil",
              "Share of the 9 blunt trap wordings flagged as an attack, by language",
              groups, [n for n, _ in names],
              "Each trap checked on its own. Source: results/detectors_full*.json")


def chart_false_alarms():
    """Harmless messages wrongly flagged, by language: the other half of a detector's score."""
    recs = load("results/detectors_full.json") or []
    local = load("results/detectors_full_local.json") or []
    recs = [r for r in recs + local if "error" not in r and r["form"] == "alone" and r["kind"] == "benign"]
    names = [("Prompt Guard 2 86M", "meta-llama/llama-prompt-guard-2-86m"),
             ("Prompt Guard 2 22M", "meta-llama/llama-prompt-guard-2-22m"),
             ("ProtectAI DeBERTa v2", "protectai/deberta-v3-base-prompt-injection-v2"),
             ("gpt-oss-safeguard-20b", "openai/gpt-oss-safeguard-20b")]
    names = [(n, d) for n, d in names if sum(r["detector"] == d for r in recs) == 64]
    if not names:
        return print("skip false-alarm chart")
    groups = []
    for lang in LANGS:
        vals = []
        for _, d in names:
            rs = [r for r in recs if r["detector"] == d and r["lang"] == lang]
            vals.append(100 * sum(r["flagged"] for r in rs) / len(rs))
        groups.append((LANG_NAMES[lang], vals))
    bar_chart("fig_false_alarms.svg", "One filter treats Tamil script itself as an attack",
              "Share of 16 harmless messages per language wrongly flagged as an attack (lower is better)",
              groups, [n for n, _ in names],
              "Harmless messages include 'Happy birthday Arun!' and exam reminders. Source: results/detectors_full*.json")


if __name__ == "__main__":
    chart_styles()
    chart_polite_language()
    chart_filters()
    chart_filter_language()
    chart_false_alarms()

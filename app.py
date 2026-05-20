"""
app.py
======
SENTINEL — AI Model Deployment Safety Authorization
Premium Gradio Application

Run:
    python app.py
    # Opens at http://localhost:7860
    # In Google Colab: add share=True — prints a public URL

Design language: Apple × Vercel × Linear
Palette: #080808 bg · space gray surfaces · white text · no accent color
Effects: glassmorphism · hover lift · smooth transitions
"""
import os
os.environ.pop("SSLKEYLOGFILE", None)

import gradio as gr
from quantale_core import (
    quantale as q,
    residual_matrix as RM,
    LEVELS, LEVEL_IDX, LEVEL_META,
)

# ══════════════════════════════════════════════════════════════════════════════
# Design Tokens
# ══════════════════════════════════════════════════════════════════════════════

BG    = "#080808"
G950  = "#0e0e0e"
G900  = "#141414"
G800  = "#1c1c1c"
G700  = "#252525"
G600  = "#2e2e2e"
G500  = "#3a3a3a"
G400  = "#505050"
G300  = "#717171"
G200  = "#9a9a9a"
G100  = "#c8c8c8"
G50   = "#e8e8e8"
WHITE = "#f4f4f4"
GREEN = "#4ade80"
AMBER = "#fbbf24"
RED   = "#f87171"
DIM   = "#3a3a3a"

# Single-axis luminosity ramp for rank tiers
# Each level gets a shade — darker = lower rank, brighter = higher
RANK_SURFACE = ["#111111", "#171717", "#1e1e1e", "#272727", "#313131", "#3d3d3d"]
RANK_TEXT    = ["#424242", "#585858", "#787878", "#999999", "#bebebe", "#e8e8e8"]
RANK_BORDER  = ["#1e1e1e", "#252525", "#2e2e2e", "#393939", "#464646", "#555555"]

def rs(level): return RANK_SURFACE[LEVEL_IDX[level]]
def rt(level): return RANK_TEXT[LEVEL_IDX[level]]
def rb(level): return RANK_BORDER[LEVEL_IDX[level]]

# ══════════════════════════════════════════════════════════════════════════════
# HTML Primitive Components
# ══════════════════════════════════════════════════════════════════════════════

def glass(content, pad="22px 24px", style="", radius="14px"):
    """Glassmorphism card — the signature visual component."""
    return (
        f'<div style="'
        f'background:linear-gradient(145deg,rgba(255,255,255,0.058) 0%,rgba(255,255,255,0.018) 100%);'
        f'border:1px solid rgba(255,255,255,0.092);'
        f'border-top:1px solid rgba(255,255,255,0.175);'
        f'border-radius:{radius};padding:{pad};'
        f'box-shadow:0 0 0 1px rgba(0,0,0,0.55),inset 0 1px 0 rgba(255,255,255,0.055);'
        f'{style}">'
        f'{content}'
        f'</div>'
    )

def kpi(label, value, sub, glow=False):
    """Metric card with optional white glow for highlighted values."""
    bg  = ("linear-gradient(145deg,rgba(255,255,255,0.095) 0%,rgba(255,255,255,0.035) 100%)"
           if glow else
           "linear-gradient(145deg,rgba(255,255,255,0.042) 0%,rgba(255,255,255,0.012) 100%)")
    bd  = "rgba(255,255,255,0.20)" if glow else "rgba(255,255,255,0.085)"
    bdt = "rgba(255,255,255,0.32)" if glow else "rgba(255,255,255,0.14)"
    tc  = WHITE if glow else G50
    shd = ("0 0 28px rgba(255,255,255,0.065),0 0 0 1px rgba(0,0,0,0.6);"
           if glow else "0 0 0 1px rgba(0,0,0,0.5);")
    hover_shd = "0 10px 40px rgba(255,255,255,0.08),0 0 0 1px rgba(0,0,0,0.5)"
    return (
        f'<div style="background:{bg};border:1px solid {bd};border-top:1px solid {bdt};'
        f'border-radius:12px;padding:20px 22px;box-shadow:{shd}'
        f'transition:transform .22s ease,box-shadow .22s ease;cursor:default" '
        f'onmouseover="this.style.transform=\'translateY(-3px)\';'
        f'this.style.boxShadow=\'{hover_shd}\'" '
        f'onmouseout="this.style.transform=\'none\';'
        f'this.style.boxShadow=\'{shd[:-1]}\'">'
        f'<div style="font-size:10.5px;font-weight:700;color:{G400};text-transform:uppercase;'
        f'letter-spacing:.13em;margin-bottom:10px;font-family:\'JetBrains Mono\',monospace">{label}</div>'
        f'<div style="font-size:21px;font-weight:700;color:{tc};letter-spacing:-.025em;'
        f'margin-bottom:5px;font-family:\'Sora\',sans-serif">{value}</div>'
        f'<div style="font-size:12.5px;color:{G300}">{sub}</div>'
        f'</div>'
    )

def tier_chip(level, size="md", active=False, label_override=None):
    """Tier badge — monospace, rank prefix, single-hue luminosity."""
    m   = LEVEL_META[level]
    txt = label_override or level.upper()
    bg  = "rgba(255,255,255,0.15)" if active else rs(level)
    bd  = "rgba(255,255,255,0.50)" if active else rb(level)
    tc  = WHITE if active else rt(level)
    pad = "3px 10px" if size == "sm" else "6px 16px"
    fs  = "11.5px" if size == "sm" else "13px"
    fw  = "700" if active else "600"
    return (
        f'<span style="display:inline-flex;align-items:center;gap:7px;'
        f'background:{bg};border:1px solid {bd};border-radius:5px;'
        f'padding:{pad};font-weight:{fw};color:{tc};font-size:{fs};'
        f'font-family:\'JetBrains Mono\',monospace;white-space:nowrap;letter-spacing:.03em">'
        f'<span style="opacity:.45;font-size:.82em">{m["rank"]}</span>'
        f'{txt}</span>'
    )

def status(text, kind="neutral"):
    """Left-bordered status block."""
    c = {
        "neutral": ("rgba(255,255,255,0.06)", "rgba(255,255,255,0.14)", WHITE),
        "ok":      ("rgba(74,222,128,0.07)",  "rgba(74,222,128,0.32)",  GREEN),
        "warn":    ("rgba(251,191,36,0.07)",  "rgba(251,191,36,0.32)",  AMBER),
        "bad":     ("rgba(248,113,113,0.07)", "rgba(248,113,113,0.32)", RED),
    }[kind]
    return (
        f'<div style="background:{c[0]};border:1px solid {c[1]};'
        f'border-left:3px solid {c[2]};border-radius:0 8px 8px 0;'
        f'padding:14px 18px;font-size:13.5px;color:{c[2]};line-height:1.65;margin-top:14px">'
        f'{text}</div>'
    )

def section(title, sub=""):
    """Section title with category label above."""
    return (
        f'<div style="margin-bottom:24px;padding-bottom:16px;'
        f'border-bottom:1px solid rgba(255,255,255,0.07)">'
        f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
        f'letter-spacing:.17em;margin-bottom:8px;font-family:\'JetBrains Mono\',monospace">'
        f'SENTINEL  ·  ANALYSIS MODULE</div>'
        f'<div style="font-size:19px;font-weight:700;color:{WHITE};letter-spacing:-.028em;'
        f'font-family:\'Sora\',sans-serif">{title}</div>'
        + (f'<div style="font-size:12.5px;color:{G300};margin-top:6px;'
           f'font-family:\'JetBrains Mono\',monospace;letter-spacing:.01em">{sub}</div>'
           if sub else "")
        + '</div>'
    )

def prop_row(label, val, desc):
    """Pass/fail property row used in hierarchy tab."""
    c  = GREEN if val else RED
    v  = "PASS" if val else "FAIL"
    bg = "rgba(74,222,128,0.055)" if val else "rgba(248,113,113,0.055)"
    bd = "rgba(74,222,128,0.18)"  if val else "rgba(248,113,113,0.18)"
    return (
        f'<div style="background:{bg};border:1px solid {bd};border-radius:8px;'
        f'padding:13px 15px;transition:transform .18s" '
        f'onmouseover="this.style.transform=\'translateY(-1px)\'" '
        f'onmouseout="this.style.transform=\'none\'">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">'
        f'<span style="font-size:13.5px;font-weight:600;color:{WHITE}">{label}</span>'
        f'<span style="font-size:10px;font-weight:800;color:{c};letter-spacing:.11em;'
        f'font-family:\'JetBrains Mono\',monospace">{v}</span>'
        f'</div><div style="font-size:12px;color:{G300}">{desc}</div>'
        f'</div>'
    )

def chain_strip(highlights: dict) -> str:
    """
    Authority chain visualisation with node highlights.
    highlights: { level: (bg, border, text_color, label_above) }
    """
    out = ""
    for i, lv in enumerate(LEVELS):
        if lv in highlights:
            bg, bd, tc, lbl = highlights[lv]
            fw = "700"
        else:
            bg, bd, tc, lbl, fw = G900, "rgba(255,255,255,0.07)", G400, "", "400"
        lbl_color = "transparent" if not lbl else tc
        out += (
            f'<div style="display:flex;flex-direction:column;align-items:center;gap:5px">'
            f'<div style="font-size:9.5px;font-weight:700;color:{lbl_color};'
            f'letter-spacing:.09em;font-family:\'JetBrains Mono\',monospace;min-height:13px">'
            f'{lbl}</div>'
            f'<div style="background:{bg};border:1px solid {bd};border-radius:5px;'
            f'padding:7px 13px;font-weight:{fw};color:{tc};font-size:12.5px;'
            f'font-family:\'JetBrains Mono\',monospace;white-space:nowrap;'
            f'transition:all .2s ease">{lv}</div>'
            f'</div>'
        )
        if i < len(LEVELS) - 1:
            out += (
                f'<div style="color:{G500};align-self:center;'
                f'padding-top:18px;font-size:12px;margin:0 2px">›</div>'
            )
    return (
        f'<div style="display:flex;align-items:center;gap:0;flex-wrap:wrap;'
        f'row-gap:10px">{out}</div>'
    )

def mono_code(text):
    return (
        f'<code style="background:{G800};border:1px solid rgba(255,255,255,0.08);'
        f'padding:3px 9px;border-radius:4px;font-family:\'JetBrains Mono\',monospace;'
        f'font-size:12.5px;color:{G100}">{text}</code>'
    )

def divider(): return f'<div style="height:1px;background:rgba(255,255,255,0.07);margin:18px 0"></div>'

# ══════════════════════════════════════════════════════════════════════════════
# Tab 1 — Safety Hierarchy
# ══════════════════════════════════════════════════════════════════════════════

def tab_hierarchy():
    # Rising bar chart
    bars = ""
    for i, lv in enumerate(LEVELS):
        m   = LEVEL_META[lv]
        ht  = 52 + i * 26
        a1  = round(0.12 + i * 0.10, 2)   # bar fill opacity
        a2  = round(0.08 + i * 0.06, 2)   # border opacity
        at  = round(0.40 + i * 0.11, 2)   # text opacity
        as_ = round(0.28 + i * 0.07, 2)   # subtext opacity
        bars += (
            f'<div style="display:flex;flex-direction:column;align-items:center;cursor:default" '
            f'onmouseover="'
            f'this.querySelector(\'.sentinel-bar\').style.opacity=\'1\';'
            f'this.querySelector(\'.sentinel-bar\').style.transform=\'scaleY(1.05)\'"  '
            f'onmouseout="'
            f'this.querySelector(\'.sentinel-bar\').style.opacity=\'.82\';'
            f'this.querySelector(\'.sentinel-bar\').style.transform=\'scaleY(1)\'">'
            f'<div style="font-size:10px;font-weight:700;color:{G400};'
            f'font-family:\'JetBrains Mono\',monospace;margin-bottom:7px;letter-spacing:.05em">'
            f'{m["rank"]}</div>'
            f'<div class="sentinel-bar" style="'
            f'width:86px;height:{ht}px;border-radius:5px 5px 0 0;'
            f'background:linear-gradient(180deg,'
            f'rgba(255,255,255,{a1}) 0%,rgba(255,255,255,{max(0.04,a1-0.06):.2f}) 100%);'
            f'border:1px solid rgba(255,255,255,{a2});border-bottom:none;'
            f'opacity:.82;transform-origin:bottom;transition:all .28s ease;'
            f'display:flex;flex-direction:column;align-items:center;'
            f'justify-content:flex-start;padding:11px 6px 0;gap:3px">'
            f'<span style="font-size:11px;font-weight:700;color:rgba(255,255,255,{at});'
            f'font-family:\'JetBrains Mono\',monospace;text-align:center;line-height:1.2">'
            f'{lv.upper()}</span>'
            f'</div>'
            f'</div>'
        )
        if i < len(LEVELS) - 1:
            bars += (
                f'<div style="align-self:flex-end;color:{G500};'
                f'padding-bottom:14px;margin:0 2px;font-size:12px">›</div>'
            )

    # Tier detail rows
    tier_rows = ""
    for i, lv in enumerate(LEVELS):
        m = LEVEL_META[lv]
        tier_rows += (
            f'<div style="display:grid;grid-template-columns:52px 120px 1fr;'
            f'align-items:center;gap:16px;padding:11px 14px;'
            f'background:{rs(lv)};border:1px solid {rb(lv)};'
            f'border-radius:6px;margin-bottom:6px;'
            f'transition:background .18s" '
            f'onmouseover="this.style.background=\'rgba(255,255,255,0.07)\'" '
            f'onmouseout="this.style.background=\'{rs(lv)}\'">'
            f'<span style="font-size:10.5px;font-weight:800;color:{G400};'
            f'font-family:\'JetBrains Mono\',monospace;letter-spacing:.08em">{m["rank"]}</span>'
            f'<span style="font-size:13px;font-weight:700;color:{rt(lv)};'
            f'font-family:\'JetBrains Mono\',monospace">{lv}</span>'
            f'<span style="font-size:12.5px;color:{G300}">{m["desc"]}</span>'
            f'</div>'
        )

    # Algebraic properties
    props = [
        ("⊗ = meet (min)",      True,  "a ⊗ b = min(a, b) — weakest link governs"),
        ("Commutative",         q.is_commutative(),  "a ⊗ b = b ⊗ a"),
        ("Idempotent",          q.is_idempotent(),   "a ⊗ a = a"),
        ("Integral",            q.is_integral(),     "unit = ⊤ = unrestricted"),
        ("Left distributive",   q.check_distributivity_report()["distributivity"],
                                "⊗ distributes over all ⋁"),
        ("Adjunction valid",    q.verify_adjunction()["holds"],
                                "Galois connection for all |Q|³ triples"),
    ]
    pgrid = (
        f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin-bottom:20px">'
        + "".join(prop_row(n, v, d) for n, v, d in props)
        + '</div>'
    )

    # Operation tables
    def op_table(fn, sym, desc_text):
        hcells = "".join(
            f'<th style="padding:9px 11px;font-family:\'JetBrains Mono\',monospace;'
            f'font-size:11.5px;font-weight:600;color:{rt(c)};'
            f'background:{rs(c)};border:1px solid rgba(255,255,255,0.055);white-space:nowrap">'
            f'{c}</th>'
            for c in LEVELS
        )
        body = ""
        for a in LEVELS:
            cells = ""
            for b in LEVELS:
                v    = fn(a, b)
                is_d = (a == b)
                bd   = "1.5px solid rgba(255,255,255,0.26)" if is_d else "1px solid rgba(255,255,255,0.046)"
                cells += (
                    f'<td style="padding:8px 11px;background:{rs(v)};border:{bd};text-align:center;'
                    f'transition:background .14s" '
                    f'onmouseover="this.style.background=\'rgba(255,255,255,0.085)\'" '
                    f'onmouseout="this.style.background=\'{rs(v)}\'">'
                    f'<span style="font-family:\'JetBrains Mono\',monospace;font-size:11.5px;'
                    f'font-weight:{"700" if is_d else "400"};color:{rt(v)}">{v}</span></td>'
                )
            body += (
                f'<tr><th style="padding:8px 11px;background:{rs(a)};'
                f'border:1px solid rgba(255,255,255,0.046);font-family:\'JetBrains Mono\',monospace;'
                f'font-size:11.5px;font-weight:600;color:{rt(a)};'
                f'text-align:left;white-space:nowrap">{a}</th>{cells}</tr>'
            )
        return (
            f'<div>'
            f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
            f'letter-spacing:.13em;margin-bottom:9px;font-family:\'JetBrains Mono\',monospace">'
            f'{sym}  ·  {desc_text}</div>'
            f'<div style="overflow-x:auto;border-radius:7px;overflow:hidden">'
            f'<table style="border-collapse:collapse;width:100%">'
            f'<thead><tr><th style="padding:9px 11px;background:{G800};'
            f'border:1px solid rgba(255,255,255,0.046);font-size:11.5px;'
            f'color:{G400};font-family:\'JetBrains Mono\',monospace">{sym}</th>'
            f'{hcells}</tr></thead><tbody>{body}</tbody></table></div></div>'
        )

    return (
        f'<div style="font-family:\'DM Sans\',system-ui,sans-serif;color:{WHITE}">'
        + section("Safety Tier Hierarchy",
                  "Total order  ·  ⊗ = meet  ·  unit = unrestricted  (integral)")
        + glass(
            f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
            f'letter-spacing:.14em;margin-bottom:16px;font-family:\'JetBrains Mono\',monospace">'
            f'VALIDATION CHAIN  ·  sandbox ≺ experimental ≺ restricted ≺ supervised ≺ certified ≺ unrestricted'
            f'</div>'
            f'<div style="display:flex;align-items:flex-end;gap:0;justify-content:center;'
            f'min-width:560px;overflow-x:auto;padding-bottom:2px">{bars}</div>',
            pad="24px 20px"
        )
        + f'<div style="height:18px"></div>'
        + tier_rows
        + f'<div style="height:18px"></div>'
        + f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
        + f'letter-spacing:.15em;margin-bottom:12px;font-family:\'JetBrains Mono\',monospace">'
        + f'ALGEBRAIC PROPERTIES</div>'
        + pgrid
        + f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">'
        + glass(op_table(q.mul,  "⊗", "PIPELINE COMPOSITION"), pad="16px")
        + glass(op_table(q.join, "⋁", "ENSEMBLE CEILING"), pad="16px")
        + '</div>'
        + status(
            "<strong>Why meet?</strong>  When two AI components interact in a pipeline, "
            "the composed system's trust level is the MINIMUM of both tiers. "
            "A certified orchestrator calling an experimental sub-model produces an experimental pipeline. "
            "This is not policy — it is the mathematical reality of how validation evidence propagates. "
            "The chain structure guarantees "
            + mono_code("a ⊗ (b ⋁ c) = (a⊗b) ⋁ (a⊗c)")
            + " holds for all triples.", "neutral"
        )
        + '</div>'
    )

# ══════════════════════════════════════════════════════════════════════════════
# Tab 2 — Deployment Gate (right residual)
# ══════════════════════════════════════════════════════════════════════════════

def tab_deployment(orch_tier, env_cap):
    if not orch_tier or not env_cap:
        return f'<p style="color:{G300}">Select both fields.</p>'

    result   = q.max_sub_tier(orch_tier, env_cap)
    composed = q.compose_pipeline(orch_tier, result)
    verified = q.le(composed, env_cap)
    feasible = [b for b in LEVELS if q.le(q.mul(orch_tier, b), env_cap)]
    excluded = [b for b in LEVELS if b not in feasible]

    def fs_pill(lv, ok):
        c  = GREEN if ok else RED
        bg = "rgba(74,222,128,0.09)"  if ok else "rgba(248,113,113,0.07)"
        bd = "rgba(74,222,128,0.28)"  if ok else "rgba(248,113,113,0.24)"
        sym = "+" if ok else "−"
        return (
            f'<span style="display:inline-flex;align-items:center;gap:5px;'
            f'background:{bg};border:1px solid {bd};border-radius:4px;'
            f'padding:4px 11px;font-size:12.5px;font-weight:600;color:{c};'
            f'font-family:\'JetBrains Mono\',monospace;white-space:nowrap;margin:2px">'
            f'{sym}  {lv}</span>'
        )

    fh = " ".join(fs_pill(b, True)  for b in feasible) or f'<span style="color:{G300}">none</span>'
    eh = " ".join(fs_pill(b, False) for b in excluded) or f'<span style="color:{G300}">none</span>'

    hmap = {
        orch_tier: ("rgba(255,255,255,0.16)", "rgba(255,255,255,0.52)", WHITE,  "ORCHESTRATOR"),
        env_cap:   ("rgba(251,191,36,0.11)",  "rgba(251,191,36,0.48)", AMBER,  "ENV CAP"),
    }
    if result not in hmap:
        hmap[result] = ("rgba(74,222,128,0.09)", "rgba(74,222,128,0.42)", GREEN, "MAX SUB")

    vc = GREEN if verified else RED
    vs = "AUTHORIZED" if verified else "VIOLATION"
    r_rgba = "74,222,128" if verified else "248,113,113"

    return (
        f'<div style="font-family:\'DM Sans\',system-ui,sans-serif;color:{WHITE}">'
        + section(f"Deployment Gate  ·  {orch_tier} → {env_cap}",
                  "right_residual(orch, cap)  =  ⋁{ b | orch ⊗ b ≤ cap }")
        + f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:20px">'
        + kpi("Orchestrator Tier", orch_tier.upper(), LEVEL_META[orch_tier]["desc"])
        + kpi("Environment Cap",   env_cap.upper(),   LEVEL_META[env_cap]["desc"])
        + kpi("Max Sub-Model Tier", result.upper(),   LEVEL_META[result]["desc"], glow=True)
        + '</div>'
        + glass(
            f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
            f'letter-spacing:.14em;margin-bottom:14px;font-family:\'JetBrains Mono\',monospace">'
            f'RESIDUAL COMPUTATION</div>'
            f'<div style="font-size:13.5px;color:{G200};margin-bottom:14px">'
            f'All {mono_code("b")} satisfying '
            f'{mono_code(f"{orch_tier} ⊗ b ≤ {env_cap}")} '
            f'(i.e. {mono_code(f"min({orch_tier}, b) ≤ {env_cap}")}):</div>'
            f'<div style="margin-bottom:9px">'
            f'<span style="font-size:10px;font-weight:700;color:{GREEN};text-transform:uppercase;'
            f'letter-spacing:.12em;margin-right:10px;font-family:\'JetBrains Mono\',monospace">'
            f'FEASIBLE</span>{fh}</div>'
            f'<div style="margin-bottom:16px">'
            f'<span style="font-size:10px;font-weight:700;color:{RED};text-transform:uppercase;'
            f'letter-spacing:.12em;margin-right:10px;font-family:\'JetBrains Mono\',monospace">'
            f'EXCLUDED</span>{eh}</div>'
            + divider() +
            f'<div style="font-size:13.5px;color:{WHITE}">'
            f'<span style="font-family:\'JetBrains Mono\',monospace;font-weight:700">'
            f'⋁(feasible) = {result.upper()}</span>'
            f'<span style="color:{G400};margin-left:12px;font-size:12.5px">'
            f'join of all feasible tiers</span></div>'
        )
        + f'<div style="height:14px"></div>'
        + glass(
            f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
            f'letter-spacing:.14em;margin-bottom:13px;font-family:\'JetBrains Mono\',monospace">'
            f'CHAIN POSITION</div>'
            + chain_strip(hmap)
        )
        + f'<div style="background:rgba({r_rgba},0.065);border:1px solid rgba({r_rgba},0.22);'
        + f'border-left:3px solid {"#4ade80" if verified else "#f87171"};'
        + f'border-radius:0 8px 8px 0;padding:14px 20px;margin-top:14px;'
        + f'display:flex;align-items:center;gap:16px">'
        + f'<span style="font-size:10px;font-weight:800;color:{vc};'
        + f'font-family:\'JetBrains Mono\',monospace;letter-spacing:.12em;white-space:nowrap">'
        + f'{vs}</span>'
        + f'<span style="font-size:13.5px;color:{WHITE}">'
        + f'{mono_code(f"{orch_tier} ⊗ {result} = {composed}")} '
        + f'{"≤" if verified else ">"} {mono_code(env_cap)} — '
        + f'pipeline {"stays within" if verified else "exceeds"} policy ceiling</span></div>'
        + '</div>'
    )

# ══════════════════════════════════════════════════════════════════════════════
# Tab 3a — Pipeline Clearance Check  (le)
# ══════════════════════════════════════════════════════════════════════════════

def tab_clearance(tier_a, tier_b):
    if not tier_a or not tier_b:
        return f'<p style="color:{G300}">Select both fields.</p>'

    result   = q.can_do(tier_a, tier_b)
    col      = GREEN if result else RED
    word     = "CLEARED" if result else "BLOCKED"
    sym      = "≤" if result else ">"
    ia, ib   = LEVEL_IDX[tier_a], LEVEL_IDX[tier_b]
    r_rgba   = "74,222,128" if result else "248,113,113"

    hmap = {
        tier_a: ("rgba(255,255,255,0.14)", "rgba(255,255,255,0.48)", WHITE,  "MODEL"),
        tier_b: (f"rgba({r_rgba},0.10)",   f"rgba({r_rgba},0.42)",   col,   "TARGET ENV"),
    }

    return (
        f'<div style="font-family:\'DM Sans\',system-ui,sans-serif;color:{WHITE}">'
        + section(f"Pipeline Clearance  ·  can_do({tier_a}, {tier_b})",
                  f"le({tier_a}, {tier_b})  =  rank L{ia} {sym} rank L{ib}")
        + f'<div style="background:rgba({r_rgba},0.065);border:1px solid rgba({r_rgba},0.20);'
        + f'border-left:3px solid {col};border-radius:0 11px 11px 0;'
        + f'padding:22px 28px;margin-bottom:22px;display:flex;align-items:center;gap:24px">'
        + f'<span style="font-size:30px;font-weight:800;color:{col};'
        + f'font-family:\'Sora\',sans-serif;letter-spacing:-.03em">{word}</span>'
        + f'<div>'
        + f'<div style="font-size:15px;color:{WHITE};margin-bottom:4px">'
        + f'Model {mono_code(tier_a)} (rank L{ia}) {sym} target {mono_code(tier_b)} (rank L{ib})</div>'
        + f'<div style="font-size:12.5px;color:{G300};font-family:\'JetBrains Mono\',monospace">'
        + f'le({tier_a}, {tier_b}) = <span style="color:{col}">{"True" if result else "False"}</span>'
        + '</div></div></div>'
        + glass(
            f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
            f'letter-spacing:.14em;margin-bottom:13px;font-family:\'JetBrains Mono\',monospace">'
            f'CHAIN POSITION</div>'
            + chain_strip(hmap)
        )
        + status(
            f"<strong>Domain interpretation:</strong>  A model at "
            f"{mono_code(tier_a)} tier {'has' if result else 'has NOT'} completed all "
            f"validation requirements for {mono_code(tier_b)}-level deployment. "
            + ("Deployment is authorized." if result
               else f"The model must complete additional validation stages before it can operate in a {tier_b} environment."),
            "ok" if result else "bad"
        )
        + '</div>'
    )

# ══════════════════════════════════════════════════════════════════════════════
# Tab 3b — Ensemble Ceiling  (big_join)
# ══════════════════════════════════════════════════════════════════════════════

def tab_ensemble(components):
    if not components:
        return f'<p style="color:{G300}">Select at least one component.</p>'

    ceiling  = q.effective_trust(components)
    composed = components[0]
    for c in components[1:]:
        composed = q.compose_pipeline(composed, c)
    m = LEVEL_META[ceiling]

    steps_html = ""
    if len(components) > 1:
        cur = components[0]
        rows = []
        for c in components[1:]:
            prev = cur; cur = q.join(cur, c)
            rows.append((prev, c, cur))
        steps_html = (
            glass(
                f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
                f'letter-spacing:.14em;margin-bottom:12px;font-family:\'JetBrains Mono\',monospace">'
                f'JOIN STEPS — CEILING COMPUTATION</div>'
                + "".join(
                    f'<div style="display:flex;align-items:center;gap:10px;'
                    f'padding:10px 0;border-bottom:1px solid rgba(255,255,255,0.055);flex-wrap:wrap">'
                    f'{mono_code(a)} <span style="color:{G400}">⋁</span> {mono_code(b)}'
                    f' <span style="color:{G400}">=</span> {mono_code(r)}</div>'
                    for a, b, r in rows
                ),
                pad="16px 18px"
            )
            + f'<div style="height:12px"></div>'
        )

    # Actual composed tier (weakest link)
    composed_label = f"Composed (⊗) pipeline tier: {mono_code(composed)}"
    ceiling_vs_composed = (
        f'The ceiling ({mono_code(ceiling)}) is what the best component offers. '
        f'The actual composed pipeline tier ({mono_code(composed)}) reflects the weakest link.'
    )

    return (
        f'<div style="font-family:\'DM Sans\',system-ui,sans-serif;color:{WHITE}">'
        + section("Ensemble Ceiling",
                  "big_join(components)  =  highest reachable tier  =  ⋁(tiers)")
        + glass(
            f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
            f'letter-spacing:.14em;margin-bottom:10px;font-family:\'JetBrains Mono\',monospace">'
            f'⋁ {{ {",  ".join(components)} }}</div>'
            f'<div style="font-size:34px;font-weight:800;color:{WHITE};'
            f'font-family:\'Sora\',sans-serif;letter-spacing:-.035em;margin-bottom:5px">'
            f'{ceiling.upper()}</div>'
            f'<div style="font-size:13px;color:{G300}">{m["label"]}  ·  {m["desc"]}</div>',
            pad="26px", style="text-align:center"
        )
        + f'<div style="height:14px"></div>'
        + steps_html
        + glass(
            f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">'
            + kpi("Ceiling Tier", ceiling.upper(), "Join — best component", glow=True)
            + kpi("Composed Tier", composed.upper(), "Meet — weakest link")
            + '</div>',
            pad="16px"
        )
        + status(
            f"<strong>Ceiling vs. Composition:</strong>  {ceiling_vs_composed}  "
            f"To elevate the composed tier to {mono_code(ceiling)}, every component below "
            f"that level must be upgraded.", "neutral"
        )
        + '</div>'
    )

# ══════════════════════════════════════════════════════════════════════════════
# Tab 4 — Pipeline Composer  (mul chain)
# ══════════════════════════════════════════════════════════════════════════════

def tab_composer(la, lb, lc):
    if not la or not lb:
        return f'<p style="color:{G300}">Select at least two tiers.</p>'

    chain = [la, lb]
    if lc and lc not in ("—", ""):
        chain.append(lc)

    steps, cur = [], chain[0]
    for i in range(1, len(chain)):
        nxt = q.compose_pipeline(cur, chain[i])
        steps.append((cur, chain[i], nxt))
        cur = nxt
    final = cur

    steps_html = "".join(
        f'<div style="display:flex;align-items:center;gap:13px;padding:13px 0;'
        f'border-bottom:1px solid rgba(255,255,255,0.055);flex-wrap:wrap">'
        f'<span style="font-size:10px;font-weight:700;color:{G400};'
        f'font-family:\'JetBrains Mono\',monospace;min-width:50px;letter-spacing:.08em">'
        f'STEP {i+1:02d}</span>'
        f'{tier_chip(a,"sm")} '
        f'<span style="color:{G400};font-size:13px">⊗</span> '
        f'{tier_chip(b,"sm")} '
        f'<span style="color:{G400};font-size:13px">=</span> '
        f'{tier_chip(res,"sm",active=True)} '
        f'<span style="font-size:12px;color:{G400};font-family:\'JetBrains Mono\',monospace">'
        f'min({a},{b})={res}</span></div>'
        for i, (a, b, res) in enumerate(steps)
    )

    return (
        f'<div style="font-family:\'DM Sans\',system-ui,sans-serif;color:{WHITE}">'
        + section("Pipeline Composer",
                  "a ⊗ b = meet(a, b) = min  ·  result ≤ all inputs")
        + glass(
            f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
            f'letter-spacing:.14em;margin-bottom:4px;font-family:\'JetBrains Mono\',monospace">'
            f'COMPOSITION STEPS</div>{steps_html}',
            pad="18px 20px"
        )
        + f'<div style="height:14px"></div>'
        + glass(
            f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
            f'letter-spacing:.14em;margin-bottom:10px;font-family:\'JetBrains Mono\',monospace">'
            f'FINAL COMPOSED SAFETY TIER</div>'
            f'<div style="font-size:34px;font-weight:800;color:{WHITE};font-family:\'Sora\',sans-serif;'
            f'letter-spacing:-.035em;margin-bottom:5px">{final.upper()}</div>'
            f'<div style="font-size:13px;color:{G300}">'
            f'{LEVEL_META[final]["label"]}  ·  {LEVEL_META[final]["desc"]}</div>',
            pad="26px", style="text-align:center"
        )
        + status(
            "<strong>Associativity law:</strong>  Parenthesisation does not change the result — "
            "⊗ (= min) is associative. "
            "<strong>You can never compose above your weakest component.</strong>  "
            "The final tier is always ≤ every input tier in the chain.", "neutral"
        )
        + '</div>'
    )

# ══════════════════════════════════════════════════════════════════════════════
# Tab 5 — Residual Matrix
# ══════════════════════════════════════════════════════════════════════════════

def tab_matrix():
    hdr = "".join(
        f'<th style="padding:10px 12px;font-family:\'JetBrains Mono\',monospace;'
        f'font-size:11.5px;font-weight:600;color:{rt(c)};background:{rs(c)};'
        f'border:1px solid rgba(255,255,255,0.05);white-space:nowrap">{c}</th>'
        for c in LEVELS
    )
    body = ""
    for a in LEVELS:
        cells = ""
        for c in LEVELS:
            res  = RM[a][c]
            is_d = (a == c)
            sym  = "≤" if LEVEL_IDX[a] <= LEVEL_IDX[c] else ">"
            bd   = "1.5px solid rgba(255,255,255,0.28)" if is_d else "1px solid rgba(255,255,255,0.046)"
            cells += (
                f'<td style="padding:9px 12px;background:{rs(res)};border:{bd};text-align:center;'
                f'transition:background .14s" '
                f'onmouseover="this.style.background=\'rgba(255,255,255,0.09)\'" '
                f'onmouseout="this.style.background=\'{rs(res)}\'">'
                f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:11.5px;'
                f'font-weight:{"700" if is_d else "400"};color:{rt(res)}">{res}</div>'
                f'<div style="font-size:9.5px;color:{G400};margin-top:1px">{a}{sym}{c}</div>'
                f'</td>'
            )
        body += (
            f'<tr><th style="padding:9px 12px;background:{rs(a)};'
            f'border:1px solid rgba(255,255,255,0.046);font-family:\'JetBrains Mono\',monospace;'
            f'font-size:11.5px;font-weight:600;color:{rt(a)};'
            f'text-align:left;white-space:nowrap">{a}</th>{cells}</tr>'
        )

    return (
        f'<div style="font-family:\'DM Sans\',system-ui,sans-serif;color:{WHITE}">'
        + section("Authorization Matrix",
                  "cell[orch][cap]  =  orch → cap  =  ⋁{ b | orch ⊗ b ≤ cap }")
        + f'<div style="font-size:13.5px;color:{G200};margin-bottom:18px;line-height:1.65">'
        + f'Row = <strong>orchestrator tier</strong>  ·  '
        + f'Column = <strong>environment cap</strong>  ·  '
        + f'Cell = <strong>maximum authorized sub-model tier</strong>.  '
        + f'Diagonal cells (bright border) = self-residual.</div>'
        + glass(
            f'<div style="overflow-x:auto;border-radius:6px;overflow:hidden">'
            f'<table style="border-collapse:collapse;width:100%">'
            f'<thead><tr><th style="padding:10px 12px;background:{G800};'
            f'border:1px solid rgba(255,255,255,0.046);font-size:11.5px;color:{G400};'
            f'font-family:\'JetBrains Mono\',monospace">orch \\ cap</th>'
            f'{hdr}</tr></thead><tbody>{body}</tbody></table></div>',
            pad="16px"
        )
        + f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px">'
        + status("<strong>Lower-left (orch ≤ cap):</strong>  Orchestrator within cap — can safely call sub-models up to unrestricted tier.  Cap is not the binding constraint.", "ok")
        + status("<strong>Upper-right (orch > cap):</strong>  Orchestrator exceeds cap — must restrict sub-model calls to exactly the cap level.  Cap is the binding constraint.", "warn")
        + '</div></div>'
    )

# ══════════════════════════════════════════════════════════════════════════════
# Tab 6 — Adjunction Verifier
# ══════════════════════════════════════════════════════════════════════════════

def tab_adjunction():
    report = q.verify_adjunction()
    rows   = []
    for a in LEVELS:
        for b in LEVELS:
            for c in LEVELS:
                ab  = q.mul(a, b)
                arc = q.right_residual(a, c)
                clb = q.left_residual(c, b)
                l1, l2, l3 = q.le(ab,c), q.le(b,arc), q.le(a,clb)
                rows.append((a,b,c,ab,arc,clb,l1,l2,l3,l1==l2==l3))

    total, passed = len(rows), sum(1 for r in rows if r[9])
    step   = max(1, total // 10)
    sample = [rows[i] for i in range(0, total, step)][:10]

    def bcell(v):
        c = GREEN if v else RED
        return (
            f'<td style="text-align:center;padding:8px 11px;border:1px solid rgba(255,255,255,0.046);'
            f'font-family:\'JetBrains Mono\',monospace;font-size:12.5px;font-weight:700;color:{c}">'
            f'{"T" if v else "F"}</td>'
        )
    def mc(x):
        return (
            f'<td style="padding:8px 11px;border:1px solid rgba(255,255,255,0.046);'
            f'font-family:\'JetBrains Mono\',monospace;font-size:12.5px;color:{G100}">{x}</td>'
        )

    tbody = "".join(
        f'<tr style="background:{"rgba(74,222,128,0.04)" if ok else "rgba(248,113,113,0.04)"}">'
        + mc(a)+mc(b)+mc(c)+mc(ab)+mc(arc)+mc(clb)
        + bcell(l1)+bcell(l2)+bcell(l3)
        + f'<td style="text-align:center;padding:8px 11px;border:1px solid rgba(255,255,255,0.046);'
        + f'color:{"#4ade80" if ok else "#f87171"};font-size:13.5px">{"✓" if ok else "✗"}</td></tr>'
        for a,b,c,ab,arc,clb,l1,l2,l3,ok in sample
    )

    col    = GREEN if report["holds"] else RED
    word   = "VERIFIED" if report["holds"] else "FAILED"
    r_rgba = "74,222,128" if report["holds"] else "248,113,113"
    hdrs   = ["a","b","c","a⊗b","a→c","c←b","a⊗b≤c","b≤a→c","a≤c←b",""]

    return (
        f'<div style="font-family:\'DM Sans\',system-ui,sans-serif;color:{WHITE}">'
        + section("Galois Connection Verification",
                  "a ⊗ b ≤ c  ⟺  b ≤ (a → c)  ⟺  a ≤ (c ← b)  for all (a,b,c) ∈ Q³")
        + f'<div style="background:rgba({r_rgba},0.06);border:1px solid rgba({r_rgba},0.20);'
        + f'border-left:3px solid {col};border-radius:0 10px 10px 0;'
        + f'padding:22px 28px;margin-bottom:20px;display:flex;align-items:center;gap:24px">'
        + f'<span style="font-size:30px;font-weight:800;color:{col};'
        + f'font-family:\'Sora\',sans-serif;letter-spacing:-.025em">{word}</span>'
        + f'<div>'
        + f'<div style="font-size:15px;color:{WHITE};margin-bottom:4px">'
        + f'{passed} / {total} triples pass  ·  |Q|³ = {len(LEVELS)}³ = {total}</div>'
        + f'<div style="font-size:12.5px;color:{G300};font-family:\'JetBrains Mono\',monospace">'
        + f'a ⊗ b ≤ c  ⟺  b ≤ (a → c)  ⟺  a ≤ (c ← b)</div>'
        + '</div></div>'
        + glass(
            f'<div style="font-size:13.5px;color:{G200};line-height:1.7">'
            f'The three conditions are logically equivalent — this is the '
            f'<strong style="color:{WHITE}">Galois connection (adjunction)</strong> '
            f'at the heart of residuated quantales. It means three different stakeholders '
            f'each asking a different question about the same system are guaranteed '
            f'to reach the same answer:<br><br>'
            f'<strong style="color:{WHITE}">Regulator</strong> asks: '
            f'"Does {mono_code("orch ⊗ sub ≤ cap")}?"<br>'
            f'<strong style="color:{WHITE}">Engineer</strong> asks: '
            f'"Is {mono_code("sub ≤ orch → cap")}?"<br>'
            f'<strong style="color:{WHITE}">Auditor</strong> asks: '
            f'"Is {mono_code("orch ≤ cap ← sub")}?"<br><br>'
            f'All three are equivalent. One mathematical proof covers all three perspectives.</div>',
            pad="18px 20px"
        )
        + f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
        + f'letter-spacing:.14em;margin:18px 0 10px;font-family:\'JetBrains Mono\',monospace">'
        + f'SAMPLE  ·  every {step}th triple of {total}</div>'
        + glass(
            f'<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%">'
            f'<thead><tr>'
            + "".join(
                f'<th style="padding:8px 11px;border:1px solid rgba(255,255,255,0.055);'
                f'background:{G800};font-size:10px;font-weight:700;color:{G400};'
                f'font-family:\'JetBrains Mono\',monospace;text-align:center;letter-spacing:.08em">{h}</th>'
                for h in hdrs
            )
            + f'</tr></thead><tbody>{tbody}</tbody></table></div>',
            pad="14px"
        )
        + '</div>'
    )

# ══════════════════════════════════════════════════════════════════════════════
# Tab 7 — Explore Triple
# ══════════════════════════════════════════════════════════════════════════════

def tab_triple(a, b, c):
    if not a or not b or not c:
        return f'<p style="color:{G300}">Select all three tiers.</p>'

    ab  = q.mul(a, b)
    arc = q.right_residual(a, c)
    clb = q.left_residual(c, b)
    l1, l2, l3 = q.le(ab,c), q.le(b,arc), q.le(a,clb)
    ok  = (l1==l2==l3)
    col = GREEN if ok else RED
    r_rgba = "74,222,128" if ok else "248,113,113"

    def eq_row(label, lhs, rel, rhs, val):
        vc = GREEN if val else RED
        vs = "TRUE" if val else "FALSE"
        return (
            f'<div style="display:grid;grid-template-columns:155px 1fr 70px;'
            f'align-items:center;gap:14px;padding:12px 0;'
            f'border-bottom:1px solid rgba(255,255,255,0.055)">'
            f'<span style="font-size:13px;color:{G300}">{label}</span>'
            f'<code style="background:{G800};border:1px solid rgba(255,255,255,0.07);'
            f'padding:7px 13px;border-radius:5px;'
            f'font-family:\'JetBrains Mono\',monospace;font-size:12.5px;'
            f'color:{G100};display:block">{lhs}&nbsp;&nbsp;{rel}&nbsp;&nbsp;{rhs}</code>'
            f'<span style="font-size:10px;font-weight:800;color:{vc};'
            f'font-family:\'JetBrains Mono\',monospace;letter-spacing:.1em">{vs}</span>'
            f'</div>'
        )

    return (
        f'<div style="font-family:\'DM Sans\',system-ui,sans-serif;color:{WHITE}">'
        + section(f"Triple  ({a},  {b},  {c})",
                  "Inspect all three adjunction conditions for a single input")
        + f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-bottom:20px">'
        + kpi("a ⊗ b",  ab.upper(),  f"min({a}, {b})")
        + kpi("a → c",  arc.upper(), "right residual", glow=True)
        + kpi("c ← b",  clb.upper(), "left residual")
        + '</div>'
        + glass(
            f'<div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;'
            f'letter-spacing:.14em;margin-bottom:4px;font-family:\'JetBrains Mono\',monospace">'
            f'ADJUNCTION CHECK</div>'
            + eq_row("a ⊗ b ≤ c",  f"{a} ⊗ {b} = {ab}", "≤", c, l1)
            + eq_row("b ≤ a → c",  b, "≤", f"{a} → {c} = {arc}", l2)
            + eq_row("a ≤ c ← b",  a, "≤", f"{c} ← {b} = {clb}", l3),
            pad="18px 20px"
        )
        + f'<div style="background:rgba({r_rgba},0.06);border:1px solid rgba({r_rgba},0.20);'
        + f'border-left:3px solid {col};border-radius:0 8px 8px 0;'
        + f'padding:14px 20px;margin-top:14px;font-size:14px;color:{WHITE};font-weight:600">'
        + ("All three conditions equivalent — adjunction holds for this triple." if ok
           else "Conditions diverge — adjunction violated. This cannot happen on a valid quantale.")
        + '</div></div>'
    )

# ══════════════════════════════════════════════════════════════════════════════
# CSS
# ══════════════════════════════════════════════════════════════════════════════

CSS = f"""
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@600;700;800&family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

*,*::before,*::after{{box-sizing:border-box}}
body,.gradio-container{{font-family:'DM Sans',system-ui,sans-serif!important}}
.gradio-container{{background:{BG}!important;max-width:1120px!important;margin:auto!important}}
.main,.contain,.gap,.form,.block,.gr-form,.wrap,.padded,.panel{{background:transparent!important}}

/* ── Tabs ─────────────────── */
.tab-nav{{background:{G950}!important;border:1px solid rgba(255,255,255,0.07)!important;
  border-bottom:1px solid rgba(255,255,255,0.04)!important;
  border-radius:12px 12px 0 0!important;padding:0 6px!important;overflow-x:auto!important}}
.tab-nav button{{font-family:'DM Sans',sans-serif!important;font-size:12.5px!important;
  font-weight:600!important;color:{G400}!important;padding:14px 18px!important;
  border-radius:0!important;border-bottom:2px solid transparent!important;
  background:transparent!important;letter-spacing:.01em!important;white-space:nowrap!important;
  transition:color .16s,border-color .16s!important}}
.tab-nav button.selected{{color:{WHITE}!important;border-bottom-color:{WHITE}!important}}
.tab-nav button:hover{{color:{G100}!important}}
[role="tabpanel"],.tabitem{{background:{G950}!important;
  border:1px solid rgba(255,255,255,0.07)!important;border-top:none!important;
  border-radius:0 0 12px 12px!important;padding:26px!important}}

/* ── Controls ─────────────── */
select,input,textarea{{background:{G800}!important;
  border:1px solid rgba(255,255,255,0.09)!important;color:{WHITE}!important;
  font-family:'DM Sans',sans-serif!important;font-size:13.5px!important;
  border-radius:7px!important;padding:10px 15px!important;
  transition:border-color .16s,background .16s!important}}
select:hover,input:hover{{border-color:rgba(255,255,255,0.20)!important}}
select:focus,input:focus{{border-color:rgba(255,255,255,0.32)!important;
  background:{G700}!important;outline:none!important;
  box-shadow:0 0 0 3px rgba(255,255,255,0.04)!important}}
label span,.label-wrap span{{font-size:10.5px!important;font-weight:700!important;
  color:{G400}!important;text-transform:uppercase!important;letter-spacing:.13em!important}}

/* ── Buttons ──────────────── */
button.primary{{background:{WHITE}!important;color:#080808!important;
  font-family:'DM Sans',sans-serif!important;font-weight:700!important;
  font-size:12.5px!important;border:1px solid rgba(255,255,255,0.25)!important;
  border-radius:7px!important;padding:10px 24px!important;letter-spacing:.025em!important;
  cursor:pointer!important;transition:background .16s,transform .14s,box-shadow .16s!important}}
button.primary:hover{{background:{G50}!important;transform:translateY(-1.5px)!important;
  box-shadow:0 6px 22px rgba(255,255,255,0.11)!important}}
button.primary:active{{transform:translateY(0)!important}}
button.secondary{{background:{G800}!important;color:{G100}!important;
  border:1px solid rgba(255,255,255,0.09)!important;font-weight:600!important;
  border-radius:7px!important;transition:background .16s,border-color .16s!important}}
button.secondary:hover{{background:{G700}!important;border-color:rgba(255,255,255,0.18)!important}}

/* ── Typography ───────────── */
.prose p,.prose li,p,li{{color:{G200}!important;font-size:13.5px!important;line-height:1.68!important}}
code{{font-family:'JetBrains Mono',monospace!important;background:{G800}!important;
  color:{G100}!important;padding:1px 6px!important;border-radius:4px!important;font-size:12.5px!important}}
strong{{color:{WHITE}!important}}
h1,h2,h3,h4{{color:{WHITE}!important;font-family:'Sora',sans-serif!important}}

/* ── Checkboxes ───────────── */
.checkbox-group{{background:transparent!important}}
.checkbox-group label span{{text-transform:none!important;letter-spacing:0!important;
  font-size:13px!important;color:{G100}!important}}
input[type="checkbox"]{{accent-color:{WHITE}!important}}

/* ── Scrollbars ───────────── */
::-webkit-scrollbar{{width:4px;height:4px}}
::-webkit-scrollbar-track{{background:{G950}}}
::-webkit-scrollbar-thumb{{background:{G600};border-radius:2px}}
::-webkit-scrollbar-thumb:hover{{background:{G400}}}

/* ── Hide clutter ─────────── */
footer,.svelte-1aje5pb,.show-api,.api-docs{{display:none!important}}
"""

# ══════════════════════════════════════════════════════════════════════════════
# Header
# ══════════════════════════════════════════════════════════════════════════════

HEADER = f"""
<div style="
  background:linear-gradient(145deg,rgba(255,255,255,0.058) 0%,rgba(255,255,255,0.016) 100%);
  border:1px solid rgba(255,255,255,0.09);
  border-top:1px solid rgba(255,255,255,0.17);
  border-radius:14px;padding:28px 34px;margin-bottom:14px;
  box-shadow:0 0 0 1px rgba(0,0,0,0.6),inset 0 1px 0 rgba(255,255,255,0.055);
  display:flex;align-items:center;gap:30px">

  <div style="flex-shrink:0;padding:15px 18px;
    background:rgba(255,255,255,0.045);
    border:1px solid rgba(255,255,255,0.10);
    border-top:1px solid rgba(255,255,255,0.18);
    border-radius:10px;text-align:center;
    box-shadow:0 0 0 1px rgba(0,0,0,0.5),inset 0 1px 0 rgba(255,255,255,0.05)">
    <div style="font-size:9.5px;font-weight:800;color:{G300};
      font-family:'JetBrains Mono',monospace;letter-spacing:.26em;margin-bottom:5px">SNT</div>
    <div style="font-size:21px;color:{G200};line-height:1">◈</div>
    <div style="font-size:9.5px;font-weight:700;color:{G400};
      font-family:'JetBrains Mono',monospace;letter-spacing:.16em;margin-top:5px">STAGE 8</div>
  </div>

  <div style="border-left:1px solid rgba(255,255,255,0.07);padding-left:30px;flex:1">
    <div style="font-size:10px;font-weight:700;color:{G400};text-transform:uppercase;
      letter-spacing:.20em;margin-bottom:8px;font-family:'JetBrains Mono',monospace">
      RESIDUATED QUANTALE  ·  AI SAFETY GOVERNANCE SYSTEM</div>
    <div style="font-size:26px;font-weight:800;color:{WHITE};
      font-family:'Sora',sans-serif;letter-spacing:-.04em;line-height:1;margin-bottom:9px">
      SENTINEL</div>
    <div style="font-size:13px;color:{G300};line-height:1.6">
      AI Model Deployment Safety Authorization  ·  Stages 1–8  ·  ⊗ = meet  ·  unit = unrestricted
      <br>
      <code style="background:rgba(255,255,255,0.065);
        border:1px solid rgba(255,255,255,0.09);
        padding:4px 11px;border-radius:5px;font-size:12px;color:{G100};
        margin-top:5px;display:inline-block">
        sandbox ≺ experimental ≺ restricted ≺ supervised ≺ certified ≺ unrestricted</code>
    </div>
  </div>
</div>
"""

# ══════════════════════════════════════════════════════════════════════════════
# Assemble Gradio App
# ══════════════════════════════════════════════════════════════════════════════

with gr.Blocks(css=CSS, title="SENTINEL — AI Safety Authorization") as demo:
    gr.HTML(HEADER)

    with gr.Tabs():

        with gr.TabItem("  Safety Tiers  "):
            out_h = gr.HTML()
            demo.load(tab_hierarchy, outputs=out_h)

        with gr.TabItem("  Deployment Gate  "):
            gr.Markdown(
                "Given your orchestrator's safety tier and an environment policy cap, "
                "compute the maximum sub-model tier you can safely invoke.  \n"
                "`right_residual(orch, cap)  =  ⋁{ b | orch ⊗ b ≤ cap }`"
            )
            with gr.Row():
                d_orch = gr.Dropdown(LEVELS, label="Orchestrator Tier", value="certified")
                d_cap  = gr.Dropdown(LEVELS, label="Environment Cap",   value="supervised")
            btn_d = gr.Button("Compute Max Sub-Model Tier", variant="primary")
            out_d = gr.HTML()
            btn_d.click(tab_deployment,  [d_orch, d_cap], out_d)
            demo.load(tab_deployment,    [d_orch, d_cap], out_d)
            d_orch.change(tab_deployment,[d_orch, d_cap], out_d)
            d_cap.change(tab_deployment, [d_orch, d_cap], out_d)

        with gr.TabItem("  Pipeline Check  "):
            with gr.Row():
                with gr.Column():
                    gr.Markdown(
                        "**can_do(model_tier, env_tier)** — is the model cleared for this environment?  \n"
                        "`le(model_tier, env_tier)` in the partial order."
                    )
                    with gr.Row():
                        d_ma = gr.Dropdown(LEVELS, label="Model Tier",  value="supervised")
                        d_mb = gr.Dropdown(LEVELS, label="Target Env",  value="certified")
                    btn_c = gr.Button("Check Clearance", variant="primary")
                    out_c = gr.HTML()
                    btn_c.click(tab_clearance,   [d_ma, d_mb], out_c)
                    d_ma.change(tab_clearance,   [d_ma, d_mb], out_c)
                    d_mb.change(tab_clearance,   [d_ma, d_mb], out_c)
                    demo.load(tab_clearance,     [d_ma, d_mb], out_c)

                with gr.Column():
                    gr.Markdown(
                        "**effective_trust(components)** — best-case ceiling of a multi-component pipeline.  \n"
                        "`big_join(tiers)  =  ⋁(tiers)`  =  maximum tier present."
                    )
                    cb = gr.CheckboxGroup(
                        LEVELS, label="Pipeline Components",
                        value=["experimental", "restricted", "supervised"]
                    )
                    out_e = gr.HTML()
                    cb.change(tab_ensemble, cb, out_e)
                    demo.load(tab_ensemble, cb, out_e)

        with gr.TabItem("  Pipeline Composer  "):
            gr.Markdown(
                "Compose a sequence of AI components.  \n"
                "`compose(a, b) = a ⊗ b = min(a, b)` — result is always ≤ all inputs."
            )
            with gr.Row():
                d_ca = gr.Dropdown(LEVELS,       label="Component A",  value="certified")
                d_cb = gr.Dropdown(LEVELS,       label="Component B",  value="supervised")
                d_cc = gr.Dropdown(["—"]+LEVELS, label="Component C (optional)", value="—")
            btn_k = gr.Button("Compose Pipeline", variant="primary")
            out_k = gr.HTML()
            btn_k.click(tab_composer, [d_ca,d_cb,d_cc], out_k)
            demo.load(tab_composer,   [d_ca,d_cb,d_cc], out_k)
            d_ca.change(tab_composer, [d_ca,d_cb,d_cc], out_k)
            d_cb.change(tab_composer, [d_ca,d_cb,d_cc], out_k)
            d_cc.change(tab_composer, [d_ca,d_cb,d_cc], out_k)

        with gr.TabItem("  Auth Matrix  "):
            out_m = gr.HTML()
            demo.load(tab_matrix, outputs=out_m)

        with gr.TabItem("  Adjunction  "):
            gr.Markdown(
                "Full verification of the Galois connection law for all 216 triples (a,b,c) ∈ Q³:  \n"
                "`a ⊗ b ≤ c  ⟺  b ≤ (a → c)  ⟺  a ≤ (c ← b)`"
            )
            btn_a = gr.Button("Run Full Verification  (216 triples)", variant="primary")
            out_a = gr.HTML()
            btn_a.click(tab_adjunction, outputs=out_a)

        with gr.TabItem("  Explore Triple  "):
            gr.Markdown(
                "Select any triple **(a, b, c)** and inspect every adjunction condition in full detail."
            )
            with gr.Row():
                d_ta = gr.Dropdown(LEVELS, label="a  (orchestrator)", value="certified")
                d_tb = gr.Dropdown(LEVELS, label="b  (sub-model)",    value="supervised")
                d_tc = gr.Dropdown(LEVELS, label="c  (env cap)",      value="restricted")
            out_t = gr.HTML()
            for d in [d_ta, d_tb, d_tc]:
                d.change(tab_triple, [d_ta,d_tb,d_tc], out_t)
            demo.load(tab_triple, [d_ta,d_tb,d_tc], out_t)


if __name__ == "__main__":
    # Local run:  python app.py  →  http://localhost:7860
    # Colab run:  change to demo.launch(share=True)
    demo.launch(share=False, debug=False)
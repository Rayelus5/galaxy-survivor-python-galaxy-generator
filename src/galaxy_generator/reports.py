"""Informe de rareza y distribución (output/reports/): CSV, JSON y una página HTML para revisarlo.

Comprueba también lo que se puede comprobar antes de dibujar: DNA únicos, reglas, cuotas y nombres.
"""

from __future__ import annotations

import csv
import html
import json
import math
from collections import Counter
from pathlib import Path

from galaxy_generator.config import Config
from galaxy_generator.plan import GalaxyPlan, plan_collection
from galaxy_generator.rarity import ABSENT, deviation_flag, expected_counts, score_collection, trait_counts
from galaxy_generator.traits import TraitSampler

# Rampa ordinal de los niveles (de Common a Legendary), validada para fondo claro y oscuro.
TIER_RAMP_LIGHT = ["#86b6ef", "#5598e7", "#2a78d6", "#1c5cab", "#104281"]
TIER_RAMP_DARK = ["#184f95", "#256abf", "#3987e5", "#6da7ec", "#9ec5f4"]


def run_rarity(cfg: Config, simulations: int = 20000) -> Path:
    plan = plan_collection(cfg)
    data = build_report(cfg, plan, simulations)
    folder = cfg.output_dir / "reports"
    folder.mkdir(parents=True, exist_ok=True)
    _write_csv(folder / "rarity_report.csv", data)
    (folder / "rarity_report.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    (folder / "rarity_report.html").write_text(_html(cfg, data), encoding="utf-8")

    checks = data["checks"]
    print(f"Colección: {data['total']} galaxias · semilla maestra {data['master_seed']}")
    print(f"  DNA repetidos: {checks['dna_duplicates']} · reglas incumplidas: {checks['rule_violations']}"
          f" · nombres repetidos: {checks['name_duplicates']}")
    for q in checks["quotas"]:
        print(f"  Cuota {q['label']}: {q['real']} de {q['target']}")
    flagged = [(t["label"], r) for t in data["distribution"] for r in t["rows"] if r["flagged"]]
    print(f"  Valores fuera de tolerancia: {len(flagged)}")
    for label, r in flagged:
        print(f"    {label} · {r['name']}: {r['real']} (esperado: unos {r['expected']:.0f})")
    print(f"Informe: {folder / 'rarity_report.html'}")
    return folder


def build_report(cfg: Config, plan: list[GalaxyPlan], simulations: int) -> dict:
    sampler = TraitSampler(cfg.traits)
    total = len(plan)
    rarity = score_collection(cfg, plan)
    counts = trait_counts(cfg, plan)
    expected = expected_counts(cfg, simulations)
    tolerance = float(cfg.collection["rarity"]["tolerance"])
    tiers = cfg.collection["rarity"]["tiers"]
    tier_names = {t["key"]: t["name"] for t in tiers}

    distribution = []
    for key in sampler.order:
        values = list(cfg.traits["traits"][key]["values"]) + ([ABSENT] if counts[key][ABSENT] else [])
        rows = []
        for value in values:
            real, exp = counts[key][value], expected[key].get(value, 0.0)
            rows.append({
                "value": value,
                "name": "No aplica" if value == ABSENT else sampler.label(key, value),
                "real": real,
                "expected": round(exp, 1),
                "flagged": deviation_flag(real, exp, total, tolerance),
            })
        distribution.append({"key": key, "label": cfg.traits["traits"][key]["label"], "rows": rows})

    galaxies = []
    for e in sorted(plan, key=lambda e: rarity[e.galaxy_id].rank):
        r = rarity[e.galaxy_id]
        galaxies.append({
            "rank": r.rank, "id": e.galaxy_id, "designation": e.designation, "name": e.name,
            "score": round(r.score, 3), "tier": tier_names[r.tier], "index": e.index, "seed": e.seed,
            "dna": e.dna, "traits": e.traits,
        })

    tier_rows = []
    for t in tiers:
        scores = [x["score"] for x in galaxies if x["tier"] == t["name"]]
        tier_rows.append({"name": t["name"], "count": len(scores),
                          "min": min(scores) if scores else None, "max": max(scores) if scores else None})

    quotas = []
    for trait, quota in cfg.collection["rarity"].get("quotas", {}).items():
        for value, target in quota["values"].items():
            quotas.append({"label": sampler.label(trait, value), "real": counts[trait][value], "target": target})

    return {
        "master_seed": cfg.master_seed,
        "total": total,
        "simulations": simulations,
        "tolerance": tolerance,
        "checks": {
            "dna_duplicates": total - len({e.dna for e in plan}),
            "rule_violations": sum(1 for e in plan if sampler.violations(e.traits)),
            "name_duplicates": total - len({e.name for e in plan}),
            "quotas": quotas,
        },
        "tiers": tier_rows,
        "distribution": distribution,
        "galaxies": galaxies,
    }


def _write_csv(path: Path, data: dict) -> None:
    keys = [t["key"] for t in data["distribution"]]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["rank", "id", "designation", "name", "score", "tier", *keys, "dna"])
        for t in data["galaxies"]:
            writer.writerow([t["rank"], t["id"], t["designation"], t["name"], t["score"], t["tier"],
                             *(t["traits"].get(k, "") for k in keys), t["dna"]])


# ---------- página HTML ----------

def _thousands(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def _fmt(x: float) -> str:
    return f"{x:,.1f}".replace(",", " ").replace(".", ",")


def _histogram_svg(data: dict) -> str:
    """Histograma de puntuaciones, apilado por nivel (rampa ordinal)."""
    tier_order = [t["name"] for t in data["tiers"]]
    scores = [(t["score"], t["tier"]) for t in data["galaxies"]]
    lo, hi = math.floor(min(s for s, _ in scores)), math.ceil(max(s for s, _ in scores))
    bins = list(range(lo, hi + 1))
    counts = {b: Counter() for b in bins}
    for s, tier in scores:
        counts[min(int(math.floor(s)), hi)][tier] += 1
    peak = max(sum(c.values()) for c in counts.values())
    top = int(math.ceil(peak / 10.0) * 10)
    w, h, left, bottom, right, top_pad = 760, 260, 40, 28, 8, 10
    plot_w, plot_h = w - left - right, h - bottom - top_pad
    slot = plot_w / len(bins)
    bar_w = min(24.0, slot - 2)
    parts = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Histograma de puntuaciones por nivel">']
    for k in range(0, top + 1, max(10, top // 5 // 10 * 10)):
        y = top_pad + plot_h * (1 - k / top)
        parts.append(f'<line class="grid" x1="{left}" x2="{w - right}" y1="{y:.1f}" y2="{y:.1f}"/>'
                     f'<text class="tick" x="{left - 6}" y="{y + 4:.1f}" text-anchor="end">{k}</text>')
    for i, b in enumerate(bins):
        x = left + i * slot + (slot - bar_w) / 2
        y = top_pad + plot_h
        tiers_here = [name for name in tier_order if counts[b][name]]
        for j, name in enumerate(tiers_here):
            n = counts[b][name]
            seg = plot_h * n / top
            gap = 2 if j < len(tiers_here) - 1 else 0
            tip = f"Puntuación {b}–{b + 1} · {name} · {n} piezas"
            cls = f"t{tier_order.index(name)}"
            parts.append(f'<rect class="seg {cls}" x="{x:.1f}" y="{y - seg:.1f}" width="{bar_w:.1f}" '
                         f'height="{max(seg - gap, 0.5):.1f}" rx="{2 if j == len(tiers_here) - 1 else 0}" '
                         f'tabindex="0" data-tip="{html.escape(tip)}"/>')
            y -= seg
        if b % 5 == 0:
            parts.append(f'<text class="tick" x="{left + i * slot + slot / 2:.1f}" y="{h - 8}" '
                         f'text-anchor="middle">{b}</text>')
    parts.append(f'<line class="axis" x1="{left}" x2="{w - right}" y1="{top_pad + plot_h}" y2="{top_pad + plot_h}"/>')
    parts.append("</svg>")
    return "".join(parts)


def _trait_block(trait: dict, total: int) -> str:
    scale = max(max(r["real"], r["expected"]) for r in trait["rows"]) or 1
    rows = []
    for r in trait["rows"]:
        exp = r["expected"]
        diff = r["real"] - exp
        rel = f" ({diff / exp * 100:+.0f} %)" if exp >= 1 else ""
        flag = ('<span class="flag"><span class="icon" aria-hidden="true">▲</span>Fuera de tolerancia</span>'
                if r["flagged"] else "")
        tip = f"{r['name']}: {r['real']} piezas · esperado ≈ {_fmt(exp)}"
        rows.append(
            f'<div class="row"><span class="name">{html.escape(r["name"])}</span>'
            f'<span class="track" tabindex="0" data-tip="{html.escape(tip)}">'
            f'<span class="bar" style="width:{r["real"] / scale * 100:.2f}%"></span>'
            f'<span class="exp" style="left:{exp / scale * 100:.2f}%"></span></span>'
            f'<span class="num">{r["real"]}</span><span class="num dim">{_fmt(exp)}</span>'
            f'<span class="num dim">{diff:+.0f}{rel}</span><span>{flag}</span></div>')
    return (f'<section class="card"><h3>{html.escape(trait["label"])}</h3>'
            f'<div class="row head"><span>Valor</span><span></span><span class="num">Real</span>'
            f'<span class="num">Esperado</span><span class="num">Diferencia</span><span></span></div>'
            + "".join(rows) + "</section>")


def _html(cfg: Config, data: dict) -> str:
    checks = data["checks"]
    flagged = sum(r["flagged"] for t in data["distribution"] for r in t["rows"])
    master = data["master_seed"]
    previews = cfg.output_dir / "previews" / f"rarest_{master}"

    tiles = [
        ("Galaxias", f"{data['total']}"),
        ("DNA repetidos", f"{checks['dna_duplicates']}"),
        ("Reglas incumplidas", f"{checks['rule_violations']}"),
        ("Nombres repetidos", f"{checks['name_duplicates']}"),
        *((f"Cuota {q['label']}", f"{q['real']} / {q['target']}") for q in checks["quotas"]),
        ("Valores fuera de tolerancia", f"{flagged}"),
    ]
    tiles_html = "".join(f'<div class="tile"><span class="label">{html.escape(k)}</span>'
                         f'<span class="value">{html.escape(v)}</span></div>' for k, v in tiles)

    legend_tiers = "".join(f'<span class="key"><span class="sw t{i}"></span>{html.escape(t["name"])}</span>'
                           for i, t in enumerate(data["tiers"]))
    tier_table = "".join(
        f'<tr><td><span class="sw t{i}"></span>{html.escape(t["name"])}</td><td class="num">{t["count"]}</td>'
        f'<td class="num">{_fmt(t["min"])} – {_fmt(t["max"])}</td></tr>'
        for i, t in enumerate(data["tiers"]))

    sampler = TraitSampler(cfg.traits)
    top_rows = []
    final = cfg.output_dir / "images"
    for t in data["galaxies"][:20]:
        # Miniatura de la colección generada; si aún no existe, la de `preview --rarest`.
        if (final / f"{t['id']}.png").exists():
            thumb = f'<img src="../images/{t["id"]}.png" alt="" loading="lazy">'
        elif (previews / f"{t['id']:04d}.png").exists():
            thumb = f'<img src="../previews/rarest_{master}/{t["id"]:04d}.png" alt="" loading="lazy">'
        else:
            thumb = ""
        traits = " · ".join(sampler.label(k, v) for k, v in t["traits"].items() if v != "none")
        top_rows.append(
            f'<tr><td class="num">{t["rank"]}</td><td class="thumb">{thumb}</td>'
            f'<td><strong>{html.escape(t["designation"])}</strong> {html.escape(t["name"])}</td>'
            f'<td>{html.escape(t["tier"])}</td><td class="num">{_fmt(t["score"])}</td>'
            f'<td class="traits">{html.escape(traits)}</td></tr>')

    blocks = "".join(_trait_block(t, data["total"]) for t in data["distribution"])
    ramp_light = "".join(f".t{i}{{fill:{c};background:{c}}}" for i, c in enumerate(TIER_RAMP_LIGHT))
    ramp_dark = "".join(f".t{i}{{fill:{c};background:{c}}}" for i, c in enumerate(TIER_RAMP_DARK))

    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Informe de rareza</title>
<style>
:root{{color-scheme:light;--page:#f9f9f7;--surface:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--muted:#898781;
--grid:#e1e0d9;--axis:#c3c2b7;--ring:rgba(11,11,11,.10);--series:#2a78d6;--warning:#fab219}}
{ramp_light}
@media (prefers-color-scheme:dark){{:root{{color-scheme:dark;--page:#0d0d0d;--surface:#1a1a19;--ink:#f0efec;
--ink2:#c3c2b7;--muted:#898781;--grid:#2c2c2a;--axis:#383835;--ring:rgba(255,255,255,.10);--series:#3987e5}}
{ramp_dark}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:32px 16px 64px}}
h1{{font-size:26px;margin:0 0 4px}} h2{{font-size:19px;margin:40px 0 12px}} h3{{font-size:15px;margin:0 0 10px}}
p{{color:var(--ink2);margin:0 0 12px;max-width:75ch}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin-top:20px}}
.tile,.card{{background:var(--surface);border:1px solid var(--ring);border-radius:8px;padding:14px 16px}}
.tile .label{{display:block;font-size:13px;color:var(--ink2)}} .tile .value{{font-size:24px;font-weight:600}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:12px}}
@media (max-width:520px){{.grid2{{grid-template-columns:1fr}}}}
.row{{display:grid;grid-template-columns:minmax(90px,1.1fr) 2fr 44px 64px 92px minmax(0,auto);gap:8px;align-items:center;
font-size:13.5px;padding:3px 0}}
.row.head{{color:var(--muted);font-size:12px}}
.num{{text-align:right;font-variant-numeric:tabular-nums}} .dim{{color:var(--ink2)}}
.track{{position:relative;height:16px;border-radius:2px;outline-offset:2px}}
.bar{{position:absolute;left:0;top:2px;height:12px;background:var(--series);border-radius:0 4px 4px 0}}
.exp{{position:absolute;top:0;width:2px;height:16px;margin-left:-1px;background:var(--ink)}}
.track:hover .bar,.track:focus .bar{{filter:brightness(1.15)}}
.flag{{font-size:12px;color:var(--ink);white-space:nowrap}} .flag .icon{{color:var(--warning);margin-right:4px}}
.legend{{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--ink2);margin:0 0 10px}}
.key{{display:inline-flex;align-items:center;gap:6px}}
.sw{{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:6px;vertical-align:-1px}}
.key .sw{{margin-right:0}} .keybar{{width:16px;height:10px;background:var(--series);border-radius:0 3px 3px 0}}
.keytick{{width:2px;height:14px;background:var(--ink)}}
svg{{width:100%;height:auto;display:block}} .grid{{stroke:var(--grid);stroke-width:1}} .axis{{stroke:var(--axis);stroke-width:1}}
.tick{{fill:var(--muted);font-size:11px;font-variant-numeric:tabular-nums}} .seg:hover,.seg:focus{{opacity:.8;outline:none}}
table{{width:100%;border-collapse:collapse;font-size:13.5px}}
th{{text-align:left;color:var(--muted);font-weight:500;font-size:12px;padding:6px 8px;border-bottom:1px solid var(--grid)}}
td{{padding:6px 8px;border-bottom:1px solid var(--grid);vertical-align:middle}}
td.traits{{color:var(--ink2)}} .thumb img{{width:56px;height:56px;border-radius:4px;display:block}}
.scroll{{overflow-x:auto}}
#tip{{position:fixed;pointer-events:none;background:var(--surface);color:var(--ink);border:1px solid var(--ring);
border-radius:6px;padding:6px 10px;font-size:13px;box-shadow:0 4px 16px rgba(0,0,0,.18);display:none;z-index:9}}
</style></head><body><main>
<h1>Informe de rareza y distribución</h1>
<p>ElClub Nebula · {data['total']} galaxias · semilla maestra {master}. Lo esperado sale de simular
{_thousands(data['simulations'])} sorteos con todas las reglas; las cuotas cuentan en número exacto.</p>
<div class="tiles">{tiles_html}</div>

<h2>Puntuaciones por nivel</h2>
<p>Puntuación = Σ −log₂(frecuencia de cada valor). Un rasgo que la galaxia no tiene cuenta como el valor «No aplica».
Los niveles se asignan por puesto: Legendary es el 3 % más raro.</p>
<div class="card"><div class="legend">{legend_tiers}</div>{_histogram_svg(data)}</div>
<div class="card" style="margin-top:12px"><table><thead><tr><th>Nivel</th><th class="num">Piezas</th>
<th class="num">Puntuación</th></tr></thead><tbody>{tier_table}</tbody></table></div>

<h2>Distribución de cada rasgo</h2>
<p>Se marca un valor cuando se aleja de lo esperado más que la tolerancia ({data['tolerance'] * 100:.0f} %) y, a la vez,
más de lo que explica el azar (3σ). Con pocas piezas esperadas, una diferencia del 20 % es azar normal.</p>
<div class="legend"><span class="key"><span class="keybar"></span>Real</span>
<span class="key"><span class="keytick"></span>Esperado</span></div>
<div class="grid2">{blocks}</div>

<h2>Las 20 más raras</h2>
<div class="card scroll"><table><thead><tr><th class="num">Puesto</th><th></th><th>Galaxia</th><th>Nivel</th>
<th class="num">Puntuación</th><th>Rasgos</th></tr></thead><tbody>{''.join(top_rows)}</tbody></table></div>
</main>
<div id="tip" role="tooltip"></div>
<script>
const tip=document.getElementById('tip');
function show(e){{const t=e.target.closest('[data-tip]');if(!t)return;tip.textContent=t.dataset.tip;tip.style.display='block';
const r=t.getBoundingClientRect(),x=e.clientX??r.left+r.width/2,y=e.clientY??r.top;
tip.style.left=Math.min(x+12,innerWidth-tip.offsetWidth-8)+'px';tip.style.top=Math.max(y-tip.offsetHeight-10,8)+'px'}}
function hide(){{tip.style.display='none'}}
document.addEventListener('pointermove',e=>{{if(e.target.closest('[data-tip]'))show(e);else hide()}});
document.addEventListener('focusin',show);document.addEventListener('focusout',hide);
</script></body></html>"""

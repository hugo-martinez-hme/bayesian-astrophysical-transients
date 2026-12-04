"""Reusable observatory UI. Illustrations are schematic, not telescope data."""
from html import escape

from src.view.visuals import CLASS_COLORS, CLASS_LABELS, NODE_LABELS, LATENT

STYLE = """
<style>
.block-container{max-width:1600px;padding:5rem 2.2rem 2rem}
[data-testid="stSidebar"]{background:#0b1524;border-right:1px solid #26374f}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:.3rem .5rem;border-radius:8px}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#19283b}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#1b344c;outline:1px solid #31516b}
[data-testid="stHeader"]{background:rgba(8,15,28,.92)}
[data-testid="stMetric"]{background:#101b2c;border:1px solid #26374f;border-radius:12px;padding:12px 15px}
[data-testid="stMetricValue"]{font-size:clamp(1.05rem,2vw,1.8rem)}
[data-testid="stButton"] button{border-radius:8px;min-height:2.6rem}
.rain-logo{display:flex;align-items:center;gap:12px;margin:6px 0 16px}.rain-logo strong{display:block;font-size:1.55rem;letter-spacing:.18em;line-height:1}.rain-logo small{font-size:.64rem;letter-spacing:.13em;color:#9aafca}
.rain-topline{display:flex;justify-content:space-between;align-items:center;gap:10px;border-bottom:1px solid #26374f;padding-bottom:12px;margin-bottom:12px;font-size:.73rem;letter-spacing:.12em;color:#9aafca;text-transform:uppercase}.rain-status{color:#81d9be;letter-spacing:.05em}.rain-status:before{content:'';display:inline-block;width:7px;height:7px;margin-right:8px;background:#81d9be;border-radius:50%}
.obs-hero{display:grid;grid-template-columns:1.05fr 1fr;min-height:320px;overflow:hidden;border:1px solid #30445e;border-radius:18px;background:linear-gradient(115deg,#11233a,#0b1425)}
.obs-hero-copy{padding:clamp(22px,3vw,48px);align-self:center}.obs-kicker{font-size:.69rem;color:#79dcf2;letter-spacing:.16em;font-weight:700;text-transform:uppercase}
.obs-hero h1{font-size:clamp(2rem,3.8vw,3.55rem);line-height:1.05;letter-spacing:-.05em;color:#f2f7ff;margin:16px 0}.obs-hero h1 span{color:#70d9ee}.obs-hero p{color:#afc2db;max-width:560px;line-height:1.65;font-size:.98rem;margin-bottom:12px}
.obs-sky{position:relative;min-height:280px;overflow:hidden;background:#080e1a}.obs-sky img{width:100%;height:100%;object-fit:cover;position:absolute;inset:0}.obs-sky-label{position:absolute;bottom:15px;right:17px;font-size:.62rem;color:#a6bad2;letter-spacing:.10em;background:#080f1acc;padding:5px 8px;border:1px solid #293d57;border-radius:5px}
.obs-section{display:flex;align-items:baseline;gap:12px;margin:12px 0 8px}.obs-section small{color:#70d9ee;font-size:.72rem;letter-spacing:.12em;font-weight:700}.obs-section strong{color:#eef5ff;font-size:1.12rem}
.obs-sources{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.obs-source{background:#101b2c;border:1px solid #26374f;border-radius:12px;overflow:hidden}.obs-source .art{height:128px;background:#080f1c}.obs-source img{width:100%;height:100%;object-fit:cover;display:block}.obs-source .copy{padding:14px 15px}.obs-source h3{color:#eef5ff;font-size:1.02rem;margin:5px 0}.obs-source p{color:#aabed8;font-size:.83rem;line-height:1.5;margin:0}.obs-source small{font-size:.65rem;letter-spacing:.12em;text-transform:uppercase}
.obs-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:5px 0 10px}.obs-kpi{background:linear-gradient(130deg,#142137,#101b2c);border:1px solid #293c55;border-top:2px solid #385878;border-radius:10px;padding:13px 15px;min-width:0}.obs-kpi small{display:block;font-size:.67rem;color:#a5b8d1;letter-spacing:.08em;text-transform:uppercase}.obs-kpi strong{display:block;color:#f0f6ff;font-size:clamp(1.12rem,2.1vw,1.85rem);line-height:1.25;margin:6px 0;overflow-wrap:anywhere;letter-spacing:-.03em;font-variant-numeric:tabular-nums}.obs-kpi em{display:block;color:#96abc4;font-size:.72rem;font-style:normal;line-height:1.4}
.obs-panel{background:#101b2c;border:1px solid #26374f;border-radius:13px;padding:17px 18px;box-sizing:border-box}.obs-panel h3{color:#eaf2ff;font-size:1.05rem;margin:0 0 4px}.obs-panel .sub{color:#9aafca;font-size:.79rem;margin:0 0 13px;line-height:1.45}
.obs-barhead{display:flex;justify-content:space-between;gap:8px;margin:9px 0 5px;color:#c6d5e8;font-size:.83rem}.obs-barhead b{color:#eaf2ff;font-variant-numeric:tabular-nums;font-weight:600;white-space:nowrap}.obs-track{height:9px;border-radius:4px;background:#24344b;overflow:hidden}.obs-fill{height:100%;border-radius:4px}
.obs-latent{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;grid-column:1/-1}.obs-latent .obs-panel{padding:14px}.obs-evidence{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5px 12px}.obs-evidence div{display:flex;justify-content:space-between;gap:8px;border-bottom:1px solid #26374f;padding:6px 0;font-size:.76rem;color:#a9bdd5}.obs-evidence b{font-weight:500;color:#eaf2ff;text-align:right}
.obs-next{background:linear-gradient(120deg,#153747,#132339);border:1px solid #2e7085;padding:12px;border-radius:9px;margin:10px 0}.obs-next strong{display:block;color:#86e5f7;font-size:1.15rem;line-height:1.25;margin:4px 0}.obs-next small{color:#abc6da;font-size:.72rem}.obs-note{color:#93a9c5;font-size:.76rem;line-height:1.5;margin:10px 0 0}
.obs-workspace{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:stretch}.obs-wide{grid-column:1/-1}.obs-stack{display:grid;gap:12px;min-width:0}
@media(max-width:1000px){.obs-sources,.obs-latent{grid-template-columns:repeat(2,minmax(0,1fr))}.obs-hero{grid-template-columns:1fr}.obs-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:700px){.block-container{padding:5rem 1rem 1rem}.obs-workspace,.obs-latent,.obs-evidence{grid-template-columns:1fr}.rain-topline{flex-wrap:wrap}}
</style>
"""


def logo_html():
    return '<div class="rain-logo"><div style="font-size:34px;color:#54d7f2">◈</div><div><strong>RAIN</strong><small>ASTROPHYSICAL LAB</small></div></div>'


def topbar_html(page):
    return f'<div class="rain-topline"><span>RAIN / LABORATORIO / {escape(page)}</span><span class="rain-status">Prototipo académico · local</span></div>'


def hero_html(image):
    return '<div class="obs-hero"><div class="obs-hero-copy"><div class="obs-kicker">Laboratorio de inferencia astronómica</div><h1>De una alerta a una <span>hipótesis científica.</span></h1><p>Clasifica fuentes astrofísicas con información incompleta, explora las causas físicas compatibles y prioriza la próxima observación mediante inferencia bayesiana.</p><div class="obs-kicker">Evidencia · Diagnóstico · Seguimiento</div></div><div class="obs-sky"><img alt="Ilustración esquemática de una galaxia" src="'+image+'"><span class="obs-sky-label">ILUSTRACIÓN · NO ES UNA OBSERVACIÓN REAL</span></div></div>'


def source_html(image, tag, title, detail, color):
    return f'<div class="obs-source"><div class="art"><img alt="Ilustración de {escape(title)}" src="{image}"></div><div class="copy"><small style="color:{color}">{escape(tag)}</small><h3>{escape(title)}</h3><p>{escape(detail)}</p></div></div>'


def section_html(index, title):
    return f'<div class="obs-section"><small>{escape(index)}</small><strong>{escape(title)}</strong></div>'


def kpis_html(items):
    return '<div class="obs-kpis">'+''.join(f'<div class="obs-kpi"><small>{escape(label)}</small><strong>{escape(str(value))}</strong><em>{escape(detail)}</em></div>' for label,value,detail in items)+'</div>'


def panel_html(title, subtitle, body):
    return f'<div class="obs-panel"><h3>{escape(title)}</h3><p class="sub">{escape(subtitle)}</p>{body}</div>'


def bar_html(label, value, color="#54d7f2", scale=1., formatted=None):
    width=max(0.,min(100.,100*float(value)/scale)) if scale>0 else 0.
    text=formatted if formatted is not None else f'{value:.1%}'
    return f'<div class="obs-barhead"><span>{escape(label)}</span><b>{escape(text)}</b></div><div class="obs-track"><div class="obs-fill" style="width:{width:.3f}%;background:{color}"></div></div>'


def posterior_html(distribution):
    bars=''.join(bar_html(CLASS_LABELS[k],v,CLASS_COLORS[k]) for k,v in sorted(distribution.items(),key=lambda p:-p[1]))
    return panel_html('Distribución posterior','Hipótesis condicionadas a la evidencia.',bars+'<div class="obs-note">Una posterior alta no garantiza un diagnóstico correcto.</div>')


def recommendation_html(gains, entropy):
    ranked=sorted(gains.items(),key=lambda p:-p[1])
    if not ranked:
        return panel_html('Seguimiento','Ganancia de información esperada','<div class="obs-next">Evidencia completa. No quedan observables pendientes.</div>')
    node,gain=ranked[0]
    body=f'<div class="obs-next"><small>PRIORIDAD 01 · MAYOR IG</small><strong>{escape(NODE_LABELS[node])}</strong><small>{gain:.3f} bits · Entropía esperada {max(0.,entropy-gain):.3f} bits</small></div>'
    body+=''.join(bar_html(NODE_LABELS[k],v,"#54d7f2" if i==0 else "#7186aa",scale=2.,formatted=f'{v:.3f} bits') for i,(k,v) in enumerate(ranked))
    return panel_html('Planificación de observaciones','Reducción esperada de incertidumbre (0–2 bits).',body+'<div class="obs-note">No contempla costes ni disponibilidad instrumental.</div>')


def evidence_html(evidence, observables):
    rows=''.join(f'<div><span>{escape(NODE_LABELS[k])}</span><b style="color:{"#70d9ee" if k in evidence else "#879ab5"}">{escape(evidence.get(k,"Sin observar").replace("_"," "))}</b></div>' for k in observables)
    return panel_html('Telemetría de entrada','Mediciones disponibles frente a evidencia desconocida.',bar_html('Cobertura',len(evidence)/len(observables),formatted=f'{len(evidence)} / {len(observables)}')+f'<div class="obs-evidence">{rows}</div>')


def latent_html(distributions):
    return '<div class="obs-latent">'+''.join(panel_html(NODE_LABELS[k],'Estado físico inferido',''.join(bar_html(s.replace('_',' '),p,'#b6a1ff') for s,p in dist.items())) for k,dist in distributions.items())+'</div>'


def workspace_html(result, evidence, observables):
    return '<div class="obs-workspace">'+posterior_html(result.prob_transitorio)+recommendation_html(result.ganancia_info_ig,result.entropia_shannon)+latent_html(result.fisica_latente)+'<div class="obs-wide">'+evidence_html(evidence,observables)+'</div></div>'


POSITIONS={'Galaxia_Anfitriona':(175,76),'Tipo_Transitorio':(600,164),'Ubicacion_Galactica':(175,321),'Extincion_Polvo':(390,321),'Luminosidad_Pico':(605,321),'Temperatura_Intrinseca':(820,321),'Velocidad_Expansion':(1035,321),'Magnitud_Aparente':(175,521),'Color_Observado':(390,521),'Emision_RayosX':(605,521),'Anchura_Lineas':(820,521),'Forma_Curva_Luz':(1035,521)}


def dag_svg(edges,evidence,focus=None):
    edges=list(edges)
    if {n for edge in edges for n in edge} != set(POSITIONS):
        raise ValueError('El DAG no coincide con los doce nodos documentados.')
    active={focus}|{n for a,b in edges if focus in (a,b) for n in (a,b)} if focus else set(POSITIONS)
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="596" viewBox="0 0 1160 596" role="img" aria-label="Red bayesiana de RAIN">','<defs><pattern id="grid" width="25" height="25" patternUnits="userSpaceOnUse"><path d="M25 0H0V25" fill="none" stroke="#26354c" stroke-width=".45"/></pattern><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5 0 10Z" fill="#7890ae"/></marker><marker id="active-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5 0 10Z" fill="#70d9ee"/></marker></defs>','<rect width="1160" height="596" rx="14" fill="#0c1626"/><rect width="1160" height="596" rx="14" fill="url(#grid)"/>']
    for y,label in [(24,'01 / CONTEXTO'),(116,'02 / OBJETIVO'),(257,'03 / PROPIEDADES Y ENTORNO'),(458,'04 / OBSERVACIONES')]:
        out.append(f'<text x="20" y="{y}" font-size="11" fill="#91a8c4" font-family="sans-serif" letter-spacing="1.8">{label}</text><path d="M20 {y+9} H1140" stroke="#293b53" stroke-dasharray="3 7"/>')
    routes={('Tipo_Transitorio','Emision_RayosX'):'M653 198 L710 239 V415 L635 487',('Tipo_Transitorio','Forma_Curva_Luz'):'M690 181 L928 239 V420 L1007 487',('Galaxia_Anfitriona','Ubicacion_Galactica'):'M175 110 V287'}
    for a,b in edges:
        x,y=POSITIONS[a]; X,Y=POSITIONS[b]
        if (a,b) in routes: path=routes[a,b]
        elif y==Y:
            sign=1 if X>x else -1; path=f'M{x+90*sign} {y} H{X-90*sign}'
        else:
            sx=x+max(-70,min(70,(X-x)*.12)); tx=X+max(-70,min(70,(x-X)*.13)); sy=y+34; ty=Y-34
            path=f'M{sx} {sy} C{sx} {(sy+ty)/2} {tx} {(sy+ty)/2} {tx} {ty}'
        highlight=focus is not None and focus in (a,b)
        opacity='1' if focus is None or highlight else '.17'
        out.append(f'<path class="dag-edge" data-source="{a}" data-target="{b}" d="{path}" fill="none" stroke="{"#70d9ee" if highlight else "#7890ae"}" stroke-width="{2.3 if highlight else 1.35}" opacity="{opacity}" marker-end="url(#{"active-arrow" if highlight else "arrow"})"/>')
    for node,(x,y) in POSITIONS.items():
        color='#f8c57b' if node=='Tipo_Transitorio' else '#b6a1ff' if node in LATENT else '#54d7f2' if node in evidence else '#8b9fb9'
        status=evidence.get(node,'Objetivo' if node=='Tipo_Transitorio' else 'Latente' if node in LATENT else 'Sin observar')
        opacity='1' if node in active else '.38'
        out.append(f'<g class="dag-node" data-node="{node}" opacity="{opacity}" font-family="sans-serif"><rect x="{x-90}" y="{y-34}" width="180" height="68" rx="10" fill="#15243a" stroke="{color}" stroke-width="{2.5 if node==focus else 1.2}"/><path d="M{x-74} {y-24} l6 6 -6 6 -6 -6Z" fill="{color}"/><text x="{x}" y="{y-3}" text-anchor="middle" fill="#eef5ff" font-size="12.5" font-weight="600">{escape(NODE_LABELS[node])}</text><text x="{x}" y="{y+17}" text-anchor="middle" fill="{color}" font-size="11">{escape(status.replace("_"," "))}</text></g>')
    return ''.join(out)+'</svg>'

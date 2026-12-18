"""Gera os SVGs do perfil do GitHub a partir de dados/perfil.json e do calendário de contribuições.

Uso:
    python scripts/gerar.py              # busca o calendário no GitHub e gera tudo em assets/
    python scripts/gerar.py --offline    # usa dados/calendario-cache.json

O calendário vem da página pública de contribuições do perfil. Ela já inclui as
contribuições privadas quando a opção "Private contributions" está ligada no perfil,
então não precisa de token.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import re
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"
ASSETS = RAIZ / "assets"

LARGURA = 840

COR = {
    "fundo": "#08111f",
    "painel": "#0d1a2e",
    "painel2": "#10223b",
    "borda": "#1c3454",
    "texto": "#e6eef8",
    "suave": "#8ea3bd",
    "apagado": "#4d6482",
    "azul": "#3b82f6",
    "ciano": "#38bdf8",
    "verde": "#34d399",
    "amarelo": "#fbbf24",
}

SANS = "'Segoe UI','Inter',Ubuntu,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'DejaVu Sans Mono',monospace"

STATUS_COR = {
    "em produção": COR["verde"],
    "no ar": COR["verde"],
    "em deploy": COR["amarelo"],
    "case técnico": COR["ciano"],
    "freelance": COR["ciano"],
}


# ---------------------------------------------------------------- utilidades

def esc(texto: str) -> str:
    return html.escape(str(texto), quote=True)


def quebrar(texto: str, max_chars: int) -> list[str]:
    linhas, atual = [], ""
    for palavra in texto.split():
        candidato = f"{atual} {palavra}".strip()
        if len(candidato) > max_chars and atual:
            linhas.append(atual)
            atual = palavra
        else:
            atual = candidato
    if atual:
        linhas.append(atual)
    return linhas


def largura_texto(texto: str, tamanho: float, mono: bool = False) -> float:
    fator = 0.61 if mono else 0.56
    return len(texto) * tamanho * fator


def svg(altura: int, corpo: str, largura: int = LARGURA, estilo: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
        f'viewBox="0 0 {largura} {altura}" fill="none">\n'
        f"<style>text{{font-family:{SANS}}} .m{{font-family:{MONO}}}{estilo}</style>\n"
        f"{corpo}\n</svg>\n"
    )


def defs_gradiente() -> str:
    return (
        "<defs>"
        f'<linearGradient id="gMarca" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{COR["azul"]}"/><stop offset="0.55" stop-color="{COR["ciano"]}"/>'
        f'<stop offset="1" stop-color="{COR["verde"]}"/></linearGradient>'
        f'<linearGradient id="gPainel" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{COR["painel2"]}"/><stop offset="1" stop-color="{COR["painel"]}"/></linearGradient>'
        "</defs>"
    )


def salvar(nome: str, conteudo: str) -> None:
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / nome).write_text(conteudo, encoding="utf-8")
    print(f"  assets/{nome}")


# ---------------------------------------------------------------- cabeçalho

def gerar_cabecalho(p: dict) -> None:
    alt = 270
    c = [defs_gradiente()]
    c.append(f'<rect x="0.5" y="0.5" width="{LARGURA-1}" height="{alt-1}" rx="16" fill="{COR["fundo"]}" stroke="{COR["borda"]}"/>')
    # grade de pontos ao fundo
    pontos = []
    for y in range(24, alt - 10, 22):
        for x in range(24, LARGURA - 10, 22):
            pontos.append(f'<circle cx="{x}" cy="{y}" r="0.9"/>')
    c.append(f'<g fill="{COR["borda"]}" opacity="0.55">{"".join(pontos)}</g>')
    c.append(f'<rect x="0" y="{alt-4}" width="{LARGURA}" height="4" fill="url(#gMarca)" rx="2"/>')

    # lado esquerdo
    c.append(f'<text x="40" y="58" class="m" font-size="12" fill="{COR["suave"]}">'
             f'<tspan fill="{COR["verde"]}">●</tspan>  {esc(p["local"].lower())}  ·  github.com/{esc(p["usuario"].lower())}</text>')
    c.append(f'<text x="38" y="118" font-size="50" font-weight="800" fill="url(#gMarca)" letter-spacing="-1">{esc(p["nome"])}</text>')
    c.append(f'<text x="40" y="150" class="m" font-size="13" font-weight="700" fill="{COR["ciano"]}" letter-spacing="1.5">{esc(p["cargo"].upper())}</text>')
    for i, linha in enumerate(quebrar(p["frase"], 52)):
        c.append(f'<text x="40" y="{184 + i*22}" font-size="15" fill="{COR["suave"]}">{esc(linha)}</text>')

    # janela de chat à direita
    jx, jy, jw, jh = 500, 36, 304, 196
    c.append(f'<rect x="{jx}" y="{jy}" width="{jw}" height="{jh}" rx="12" fill="url(#gPainel)" stroke="{COR["borda"]}"/>')
    c.append(f'<rect x="{jx}" y="{jy}" width="{jw}" height="34" rx="12" fill="{COR["painel2"]}"/>')
    c.append(f'<rect x="{jx}" y="{jy+22}" width="{jw}" height="12" fill="{COR["painel2"]}"/>')
    c.append(f'<line x1="{jx}" y1="{jy+34}" x2="{jx+jw}" y2="{jy+34}" stroke="{COR["borda"]}"/>')
    c.append(f'<circle cx="{jx+20}" cy="{jy+17}" r="5" fill="url(#gMarca)"/>')
    c.append(f'<text x="{jx+34}" y="{jy+21}" class="m" font-size="11" fill="{COR["texto"]}">assistente</text>')
    c.append(f'<text x="{jx+jw-16}" y="{jy+21}" class="m" font-size="10" fill="{COR["verde"]}" text-anchor="end">● online</text>')

    y = jy + 58
    for i, (quem, texto) in enumerate(p["chat"]):
        atraso = 0.4 + i * 0.9
        tam = 12
        w = largura_texto(texto, tam) + 24
        if quem == "user":
            x = jx + jw - 14 - w
            fundo, cor = COR["azul"], "#ffffff"
        else:
            x = jx + 14
            fundo, cor = COR["painel"], COR["texto"]
        c.append(
            f'<g class="msg" style="animation-delay:{atraso:.1f}s">'
            f'<rect x="{x:.0f}" y="{y-16}" width="{w:.0f}" height="26" rx="9" fill="{fundo}" '
            f'stroke="{COR["borda"] if quem != "user" else fundo}"/>'
            f'<text x="{x+12:.0f}" y="{y+1}" font-size="{tam}" fill="{cor}">{esc(texto)}</text></g>'
        )
        y += 34 if quem == "user" else 30
    atraso = 0.4 + len(p["chat"]) * 0.9
    c.append(f'<g class="msg" style="animation-delay:{atraso:.1f}s">'
             f'<text x="{jx+16}" y="{y+2}" class="m" font-size="12" fill="{COR["ciano"]}">▍</text></g>')
    c.append(f'<g class="msg cursor" style="animation-delay:{atraso:.1f}s"></g>')

    estilo = (
        " .msg{opacity:0;animation:aparece .5s ease forwards}"
        " @keyframes aparece{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
    )
    salvar("cabecalho.svg", svg(alt, "\n".join(c), estilo=estilo))


# ---------------------------------------------------------------- títulos de seção

def gerar_secao(numero: int, titulo: str, comentario: str) -> str:
    nome = f"secao-{numero:02d}.svg"
    c = [defs_gradiente()]
    c.append(f'<rect x="0.5" y="0.5" width="{LARGURA-1}" height="47" rx="10" fill="{COR["fundo"]}" stroke="{COR["borda"]}"/>')
    c.append(f'<rect x="0" y="10" width="4" height="28" rx="2" fill="url(#gMarca)"/>')
    c.append(f'<text x="22" y="30" class="m" font-size="13" font-weight="700" fill="{COR["ciano"]}">{numero:02d}</text>')
    c.append(f'<text x="52" y="31" font-size="17" font-weight="700" fill="{COR["texto"]}">{esc(titulo)}</text>')
    c.append(f'<text x="{LARGURA-22}" y="30" class="m" font-size="11" fill="{COR["apagado"]}" text-anchor="end">{esc(comentario)}</text>')
    salvar(nome, svg(48, "\n".join(c)))
    return nome


# ---------------------------------------------------------------- sobre

def gerar_sobre(p: dict) -> None:
    linhas = p["sobre"]
    alt = 36 + len(linhas) * 34
    cores = [COR["verde"], COR["ciano"], COR["azul"], COR["ciano"], COR["verde"]]
    c = [defs_gradiente(), f'<rect x="0.5" y="0.5" width="{LARGURA-1}" height="{alt-1}" rx="12" fill="url(#gPainel)" stroke="{COR["borda"]}"/>']
    for i, (rotulo, valor) in enumerate(linhas):
        y = 42 + i * 34
        cor = cores[i % len(cores)]
        c.append(f'<rect x="28" y="{y-9}" width="7" height="7" rx="1.5" fill="{cor}" transform="rotate(45 31.5 {y-5.5})"/>')
        c.append(f'<text x="48" y="{y}" class="m" font-size="11.5" font-weight="700" fill="{cor}" letter-spacing="1.2">{esc(rotulo)}</text>')
        c.append(f'<text x="170" y="{y}" font-size="15" fill="{COR["texto"]}">{esc(valor)}</text>')
    salvar("sobre.svg", svg(alt, "\n".join(c)))


# ---------------------------------------------------------------- cards

def card(x: float, y: float, w: float, h: float, d: dict, idx: int) -> str:
    cor = STATUS_COR.get(d["status"], COR["ciano"])
    acentos = [COR["azul"], COR["ciano"], COR["verde"], COR["ciano"]]
    acento = acentos[idx % len(acentos)]
    c = [f'<g transform="translate({x},{y})">']
    c.append(f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="url(#gPainel)" stroke="{COR["borda"]}"/>')
    c.append(f'<rect x="0" y="0" width="{w}" height="3" rx="1.5" fill="{acento}" opacity="0.9"/>')
    c.append(f'<text x="22" y="34" class="m" font-size="10.5" font-weight="700" fill="{acento}" letter-spacing="1.3">{esc(d["tag"])}</text>')
    # selo de status
    st = d["status"]
    sw = largura_texto(st, 10.5, mono=True) + 26
    c.append(f'<rect x="{w-22-sw:.0f}" y="19" width="{sw:.0f}" height="22" rx="11" fill="{cor}" fill-opacity="0.1" stroke="{cor}" stroke-opacity="0.5"/>')
    c.append(f'<circle cx="{w-22-sw+12:.0f}" cy="30" r="3" fill="{cor}"><animate attributeName="opacity" values="1;.3;1" dur="2s" repeatCount="indefinite"/></circle>')
    c.append(f'<text x="{w-22-sw+20:.0f}" y="34" class="m" font-size="10.5" fill="{cor}">{esc(st)}</text>')
    c.append(f'<text x="22" y="68" font-size="22" font-weight="800" fill="{COR["texto"]}">{esc(d["titulo"])}</text>')
    for i, linha in enumerate(quebrar(d["texto"], 50 if w < 600 else 104)[:4]):
        c.append(f'<text x="22" y="{96 + i*20}" font-size="13.5" fill="{COR["suave"]}">{esc(linha)}</text>')
    # chips de stack
    cx = 22
    for item in d["stack"]:
        cw = largura_texto(item, 11, mono=True) + 20
        c.append(f'<rect x="{cx:.0f}" y="{h-42}" width="{cw:.0f}" height="24" rx="12" fill="{acento}" fill-opacity="0.08" stroke="{acento}" stroke-opacity="0.45"/>')
        c.append(f'<text x="{cx+10:.0f}" y="{h-26}" class="m" font-size="11" fill="{acento}">{esc(item)}</text>')
        cx += cw + 8
    if d.get("privado"):
        c.append(f'<text x="{w-22}" y="{h-26}" class="m" font-size="10" fill="{COR["apagado"]}" text-anchor="end">🔒 código privado</text>')
    c.append("</g>")
    return "".join(c)


def gerar_grade(nome: str, itens: list[dict]) -> None:
    gap, h = 14, 218
    w = (LARGURA - gap) / 2
    linhas = math.ceil(len(itens) / 2)
    alt = linhas * h + (linhas - 1) * gap - (40 if len(itens) % 2 else 0)
    c = [defs_gradiente()]
    for i, item in enumerate(itens):
        x = (i % 2) * (w + gap)
        y = (i // 2) * (h + gap)
        largura = LARGURA if (i == len(itens) - 1 and len(itens) % 2) else w
        c.append(card(x, y, largura, h if largura == w else 178, item, i))
    salvar(nome, svg(alt, "\n".join(c)))


# ---------------------------------------------------------------- stack

def gerar_stack(p: dict) -> None:
    acentos = [COR["verde"], COR["ciano"], COR["azul"], COR["ciano"]]
    c, y = [defs_gradiente()], 36
    blocos = []
    for i, (grupo, itens) in enumerate(p["stack"]):
        acento = acentos[i % len(acentos)]
        blocos.append(f'<text x="28" y="{y}" class="m" font-size="11.5" font-weight="700" fill="{acento}" letter-spacing="1.3">{esc(grupo)}</text>')
        x, y = 28, y + 14
        for item in itens:
            cw = largura_texto(item, 12, mono=True) + 22
            if x + cw > LARGURA - 28:
                x, y = 28, y + 34
            blocos.append(f'<rect x="{x:.0f}" y="{y}" width="{cw:.0f}" height="26" rx="7" fill="{COR["fundo"]}" stroke="{COR["borda"]}"/>')
            blocos.append(f'<text x="{x+11:.0f}" y="{y+17}" class="m" font-size="12" fill="{COR["texto"]}">{esc(item)}</text>')
            x += cw + 8
        y += 62
    alt = y - 18
    c.append(f'<rect x="0.5" y="0.5" width="{LARGURA-1}" height="{alt-1}" rx="12" fill="url(#gPainel)" stroke="{COR["borda"]}"/>')
    c.extend(blocos)
    salvar("stack.svg", svg(alt, "\n".join(c)))


# ---------------------------------------------------------------- contribuições

def buscar_calendario(usuario: str) -> list[list]:
    url = f"https://github.com/users/{usuario}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "perfil-generator"})
    pagina = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    dias = {}
    for tag in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", pagina):
        data = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        ident = re.search(r'\sid="([^"]+)"', tag)
        if data and ident:
            dias[data.group(1)] = ident.group(1)
    dicas = dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', pagina))
    calendario = []
    for data, ident in dias.items():
        m = re.match(r"\s*(\d[\d,]*)", dicas.get(ident, ""))
        calendario.append([data, int(m.group(1).replace(",", "")) if m else 0])
    calendario.sort()
    if len(calendario) < 300:
        raise RuntimeError(f"calendário incompleto ({len(calendario)} dias)")
    return calendario


def metricas(cal: list[list]) -> dict:
    total = sum(c for _, c in cal)
    ativos = [c for _, c in cal if c > 0]
    maior = atual = 0
    for _, c in cal:
        atual = atual + 1 if c > 0 else 0
        maior = max(maior, atual)
    por_mes: dict[str, int] = {}
    for d, c in cal:
        por_mes[d[:7]] = por_mes.get(d[:7], 0) + c
    mes_top = max(por_mes, key=por_mes.get)
    return {
        "total": total,
        "ativos": len(ativos),
        "maior_seq": maior,
        "media": total / len(ativos) if ativos else 0,
        "mes_top": mes_top,
        "mes_top_total": por_mes[mes_top],
    }


MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def misturar(a: str, b: str, t: float) -> str:
    a_, b_ = [int(a[i:i+2], 16) for i in (1, 3, 5)], [int(b[i:i+2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a_, b_))


def cor_nivel(t: float) -> str:
    if t <= 0:
        return "#152a45"
    if t < 0.5:
        return misturar("#1d4ed8", COR["ciano"], t / 0.5)
    return misturar(COR["ciano"], COR["verde"], (t - 0.5) / 0.5)


def gerar_metricas(cal: list[list]) -> None:
    m = metricas(cal)
    ano, mes = m["mes_top"].split("-")
    tiles = [
        (f'{m["total"]:,}'.replace(",", "."), "CONTRIBUIÇÕES", "último ano · com privadas", COR["azul"]),
        (str(m["ativos"]), "DIAS ATIVOS", "com pelo menos um commit", COR["ciano"]),
        (f'{m["maior_seq"]} dias', "MAIOR SEQUÊNCIA", "dias seguidos com commit", COR["verde"]),
        (f'{m["media"]:.1f}'.replace(".", ","), "POR DIA ATIVO", f'pico: {MESES[int(mes)-1]}/{ano[2:]} ({m["mes_top_total"]})', COR["ciano"]),
    ]
    gap, th = 12, 104
    tw = (LARGURA - 3 * gap) / 4
    c = [defs_gradiente()]
    for i, (valor, rotulo, sub, cor) in enumerate(tiles):
        x = i * (tw + gap)
        c.append(f'<rect x="{x+0.5:.1f}" y="0.5" width="{tw-1:.1f}" height="{th-1}" rx="12" fill="url(#gPainel)" stroke="{COR["borda"]}"/>')
        c.append(f'<rect x="{x+18:.1f}" y="16" width="22" height="3" rx="1.5" fill="{cor}"/>')
        c.append(f'<text x="{x+18:.1f}" y="56" font-size="30" font-weight="800" fill="{COR["texto"]}">{esc(valor)}</text>')
        c.append(f'<text x="{x+18:.1f}" y="76" class="m" font-size="10.5" font-weight="700" fill="{cor}" letter-spacing="1.2">{esc(rotulo)}</text>')
        c.append(f'<text x="{x+18:.1f}" y="92" class="m" font-size="10" fill="{COR["apagado"]}">{esc(sub)}</text>')

    # gráfico 3D
    oy = th + 16
    ph = 330
    c.append(f'<rect x="0.5" y="{oy+0.5}" width="{LARGURA-1}" height="{ph-1}" rx="12" fill="url(#gPainel)" stroke="{COR["borda"]}"/>')
    c.append(f'<text x="24" y="{oy+32}" class="m" font-size="11.5" font-weight="700" fill="{COR["ciano"]}" letter-spacing="1.3">CONTRIBUIÇÕES NO ÚLTIMO ANO · 3D</text>')
    c.append(f'<text x="{LARGURA-24}" y="{oy+32}" class="m" font-size="10.5" fill="{COR["apagado"]}" text-anchor="end">altura = commits do dia · atualizado todo dia</text>')

    # semanas a partir do primeiro domingo
    inicio = dt.date.fromisoformat(cal[0][0])
    grade: dict[tuple[int, int], int] = {}
    for d, cnt in cal:
        dia = dt.date.fromisoformat(d)
        idx = (dia - inicio).days + (inicio.weekday() + 1) % 7
        grade[(idx // 7, idx % 7)] = cnt
    semanas = max(w for w, _ in grade) + 1
    maximo = max(grade.values()) or 1

    # vetores de projeção
    wx, wy = 12.8, -1.8   # semana: para a direita, levemente para cima
    dx, dy = 5.6, 6.2     # dia: para baixo e para a direita
    cell = 0.78
    ox = 46
    oy3 = oy + 222

    def ponto(w: float, d: float, h: float = 0.0) -> tuple[float, float]:
        return ox + w * wx + d * dx, oy3 + w * wy + d * dy - h

    def poli(pts) -> str:
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)

    barras = []
    for d in range(7):
        for w in range(semanas - 1, -1, -1):
            if (w, d) not in grade:
                continue
            cnt = grade[(w, d)]
            t = math.sqrt(cnt / maximo) if cnt else 0
            h = 0 if cnt == 0 else 3 + 70 * t
            base = cor_nivel(t)
            topo = misturar(base, "#ffffff", 0.18) if cnt else base
            lado = misturar(base, "#000000", 0.35)
            frente = misturar(base, "#000000", 0.2)
            w0, w1, d0, d1 = w, w + cell, d, d + cell
            if h > 0:
                barras.append(f'<polygon points="{poli([ponto(w0,d0,0),ponto(w0,d1,0),ponto(w0,d1,h),ponto(w0,d0,h)])}" fill="{lado}"/>')
                barras.append(f'<polygon points="{poli([ponto(w0,d1,0),ponto(w1,d1,0),ponto(w1,d1,h),ponto(w0,d1,h)])}" fill="{frente}"/>')
            barras.append(f'<polygon points="{poli([ponto(w0,d0,h),ponto(w1,d0,h),ponto(w1,d1,h),ponto(w0,d1,h)])}" fill="{topo}"/>')
    c.append("<g>" + "".join(barras) + "</g>")

    # rótulos de mês na borda da frente
    vistos = set()
    for d, _ in cal:
        dia = dt.date.fromisoformat(d)
        if dia.day <= 7 and dia.month not in vistos and dia.weekday() == 6:
            vistos.add(dia.month)
            idx = (dia - inicio).days + (inicio.weekday() + 1) % 7
            x, y = ponto(idx // 7, 7.9)
            c.append(f'<text x="{x:.0f}" y="{y+10:.0f}" class="m" font-size="10" fill="{COR["suave"]}">{MESES[dia.month-1]}</text>')

    # legenda
    lx = LARGURA - 190
    ly = oy + ph - 26
    c.append(f'<text x="{lx}" y="{ly+9}" class="m" font-size="10" fill="{COR["apagado"]}">menos</text>')
    for i, t in enumerate([0, 0.15, 0.35, 0.6, 0.85, 1]):
        c.append(f'<rect x="{lx+44+i*16}" y="{ly}" width="12" height="12" rx="2" fill="{cor_nivel(t)}"/>')
    c.append(f'<text x="{lx+44+6*16+4}" y="{ly+9}" class="m" font-size="10" fill="{COR["apagado"]}">mais</text>')

    hoje = dt.date.fromisoformat(cal[-1][0])
    c.append(f'<text x="24" y="{ly+9}" class="m" font-size="10" fill="{COR["apagado"]}">últimos dados: {hoje.strftime("%d/%m/%Y")}</text>')

    salvar("metricas.svg", svg(th + 16 + ph, "\n".join(c)))


# ---------------------------------------------------------------- rodapé

def gerar_rodape() -> None:
    alt = 90
    c = [defs_gradiente()]
    c.append(
        f'<path d="M0 50 C 140 20, 280 80, 420 50 S 700 20, 840 50 L840 90 L0 90 Z" fill="url(#gMarca)" opacity="0.35">'
        '<animate attributeName="d" dur="8s" repeatCount="indefinite" values="'
        'M0 50 C 140 20, 280 80, 420 50 S 700 20, 840 50 L840 90 L0 90 Z;'
        'M0 50 C 140 80, 280 20, 420 50 S 700 80, 840 50 L840 90 L0 90 Z;'
        'M0 50 C 140 20, 280 80, 420 50 S 700 20, 840 50 L840 90 L0 90 Z"/></path>'
    )
    c.append('<path d="M0 62 C 200 40, 380 90, 560 62 S 760 45, 840 62 L840 90 L0 90 Z" fill="url(#gMarca)" opacity="0.6"/>')
    c.append(f'<text x="420" y="22" class="m" font-size="11" fill="{COR["suave"]}" text-anchor="middle">'
             f'<tspan fill="{COR["verde"]}">✓</tspan> gerado por Python · atualizado pelo GitHub Actions</text>')
    salvar("rodape.svg", svg(alt, "\n".join(c)))


# ---------------------------------------------------------------- principal

def main() -> None:
    p = json.loads((DADOS / "perfil.json").read_text(encoding="utf-8"))
    cache = DADOS / "calendario-cache.json"
    if "--offline" in sys.argv:
        cal = json.loads(cache.read_text())
    else:
        try:
            cal = buscar_calendario(p["usuario"])
            cache.write_text(json.dumps(cal))
        except Exception as erro:  # sem rede: usa o último calendário salvo
            print(f"aviso: calendário não atualizado ({erro}); usando o cache")
            cal = json.loads(cache.read_text())

    print("gerando:")
    gerar_cabecalho(p)
    gerar_secao(1, "Sobre mim", "# quem sou")
    gerar_sobre(p)
    gerar_secao(2, "IA em produção", "# no trabalho · HS Desk")
    gerar_grade("ia-em-producao.svg", p["ia_em_producao"])
    gerar_secao(3, "Projetos", "# feitos por mim")
    gerar_grade("projetos.svg", p["projetos"])
    gerar_secao(4, "Stack", "# o que uso no dia a dia")
    gerar_stack(p)
    gerar_secao(5, "Atividade", "# dados reais, atualizados todo dia")
    gerar_metricas(cal)
    gerar_secao(6, "Contato", "# fale comigo")
    gerar_rodape()


if __name__ == "__main__":
    main()

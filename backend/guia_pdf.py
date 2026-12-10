"""Guia de montagem em PDF: resumo, ordem das camadas, cor de cada uma e onde colar cada avulsa."""
import io

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from scipy import ndimage as ndi

from core.preview import hex_para_rgb, preview

MARGEM = 16 * mm
LARG, ALT = A4
DESTAQUE = (230, 120, 20)


def _n(v, casas=0):
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def avulsas_numeradas(mask, px_mm):
    """Peças avulsas de uma camada, numeradas de cima pra baixo, da esquerda pra direita."""
    rot, n = ndi.label(mask, structure=np.ones((3, 3)))
    pecas = []
    for i, sl in enumerate(ndi.find_objects(rot), 1):
        cy, cx = ndi.center_of_mass(rot[sl] == i)
        pecas.append({
            "rot": i,
            "x": (sl[1].start + cx) / px_mm, "y": (sl[0].start + cy) / px_mm,
            "w": (sl[1].stop - sl[1].start) / px_mm, "h": (sl[0].stop - sl[0].start) / px_mm,
        })
    pecas.sort(key=lambda p: (round(p["y"] / 15), p["x"]))  # faixas de 15 mm, depois x
    for i, p in enumerate(pecas, 1):
        p["num"] = i
    return pecas, rot


def _clarear(c, f):
    return tuple(int(v + (255 - v) * f) for v in c)


def diagrama(r, k, cor, pecas, rot, lado=1100):
    """Camada k sobre a de trás (clara), com as avulsas em destaque e numeradas."""
    h, w = r.camadas[k].shape
    s = lado / max(w, h)
    tam = (max(1, int(w * s)), max(1, int(h * s)))

    def red(m):
        return np.array(Image.fromarray((m * 255).astype(np.uint8)).resize(tam, Image.BILINEAR)) > 127

    img = np.full((tam[1], tam[0], 3), 255, np.uint8)
    if k > 0:
        img[red(r.camadas[k - 1])] = (226, 228, 232)       # camada de trás: onde esta apoia
    presa = r.camadas[k] & ~r.avulsas[k]
    img[red(presa)] = _clarear(cor, 0.25)
    av = red(r.avulsas[k])
    img[av] = DESTAQUE
    borda = ndi.binary_dilation(red(r.camadas[k]), iterations=1) & ~red(r.camadas[k])
    img[borda] = (60, 60, 60)
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    fonte = ImageFont.load_default(size=max(16, lado // 42))
    for p in pecas:
        x, y, t = p["x"] * r.px_mm * s, p["y"] * r.px_mm * s, str(p["num"])
        x0, y0, x1, y1 = d.textbbox((0, 0), t, font=fonte)
        tw, th = x1 - x0, y1 - y0
        raio = max(tw, th) / 2 + 5
        d.ellipse([x - raio, y - raio, x + raio, y + raio], fill="white", outline=(40, 40, 40), width=2)
        d.text((x - tw / 2 - x0, y - th / 2 - y0), t, fill=(20, 20, 20), font=fonte)
    return pil


def _imagem(c, pil, x, y, w_max, h_max):
    """Desenha a imagem encaixada na caixa, alinhada ao topo. Devolve a altura usada."""
    iw, ih = pil.size
    s = min(w_max / iw, h_max / ih)
    w, h = iw * s, ih * s
    c.drawImage(ImageReader(pil), x + (w_max - w) / 2, y - h, w, h)
    c.setStrokeColor(colors.HexColor("#999999"))
    c.setLineWidth(0.4)
    c.rect(x + (w_max - w) / 2, y - h, w, h)
    return h


def _cabecalho(c, titulo, sub, pagina):
    c.setFillColor(colors.HexColor("#111111"))
    c.setFont("Helvetica-Bold", 16)
    c.drawString(MARGEM, ALT - MARGEM - 4, titulo)
    c.setFont("Helvetica", 9.5)
    c.setFillColor(colors.HexColor("#555555"))
    c.drawString(MARGEM, ALT - MARGEM - 18, sub)
    c.drawRightString(LARG - MARGEM, 10 * mm, f"Página {pagina}")
    c.setStrokeColor(colors.HexColor("#cccccc"))
    c.setLineWidth(0.6)
    c.line(MARGEM, ALT - MARGEM - 24, LARG - MARGEM, ALT - MARGEM - 24)
    return ALT - MARGEM - 38


def _tabela(c, y, colunas, linhas, larguras, amostras=None):
    """Tabela simples. amostras: {índice da linha: cor hex} desenha um quadradinho na 2ª coluna."""
    x0 = MARGEM
    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColor(colors.HexColor("#555555"))
    x = x0
    for t, w in zip(colunas, larguras):
        c.drawString(x, y, t)
        x += w
    y -= 4
    c.setStrokeColor(colors.HexColor("#bbbbbb"))
    c.line(x0, y, x0 + sum(larguras), y)
    c.setFont("Helvetica", 9.5)
    for i, lin in enumerate(linhas):
        y -= 13
        x = x0
        for j, (t, w) in enumerate(zip(lin, larguras)):
            dx = 0
            if amostras and j == 1 and i in amostras:
                c.setFillColor(colors.HexColor(amostras[i]))
                c.setStrokeColor(colors.HexColor("#666666"))
                c.rect(x, y - 1.5, 9, 9, fill=1, stroke=1)
                dx = 13
            c.setFillColor(colors.HexColor("#111111"))
            c.drawString(x + dx, y, str(t))
            x += w
    return y - 10


def gerar_guia(r, cores, resumo, nome):
    """r: Resultado em resolução cheia. cores: hex por camada. Devolve os bytes do PDF."""
    n = len(r.camadas)
    p = r.params
    ind = resumo["indicadores"]
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"Guia de montagem - {nome}")
    c.setAuthor("Multicamadas")
    pag = 1

    # ---- página 1: resumo ----
    y = _cabecalho(c, f"Guia de montagem: {nome}",
                   f"{_n(ind['largura_mm'])} × {_n(ind['altura_mm'])} mm · {n} camadas de {_n(p.espessura, 1)} mm · "
                   f"{_n(ind['profundidade_mm'], 1)} mm de profundidade", pag)
    pv = preview(r.camadas, [hex_para_rgb(x) for x in cores])
    pv.thumbnail((1400, 1400))
    h = _imagem(c, pv, MARGEM, y, LARG - 2 * MARGEM, 105 * mm)
    y -= h + 16
    c.setFont("Helvetica-Bold", 11)
    c.setFillColor(colors.HexColor("#111111"))
    c.drawString(MARGEM, y, "Camadas, de trás para a frente")
    y -= 16
    linhas, amostras = [], {}
    for k, cam in enumerate(resumo["camadas"]):
        papel = "fundo (placa inteira)" if k == 0 else "frente" if k == n - 1 else ""
        linhas.append([f"{k + 1:02d}", cores[k].upper(), f"camada_{k + 1:02d}.svg", cam["pecas"], cam["avulsas"] or "-",
                       f"{_n(cam['corte_mm'] / 1000, 2)} m", papel])
        amostras[k] = cores[k]
    y = _tabela(c, y, ["Nº", "Cor", "Arquivo", "Peças", "Avulsas", "Corte", ""], linhas,
                [22, 70, 92, 40, 46, 52, 120], amostras)
    y -= 4
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#444444"))
    c.drawString(MARGEM, y, f"Total: {ind['pecas']} peças ({ind['avulsas']} avulsas), {_n(ind['corte_m'], 2)} m de corte.")
    y -= 22
    for t in ["Nos SVGs: vermelho = corte · azul = marcação leve (onde colar as avulsas da camada seguinte) ·",
              "preto = gravação do número da camada.",
              "Montagem: empilhe da camada 01 (fundo) até a última. Cada camada tem o número gravado no canto",
              "inferior esquerdo.",
              "As peças avulsas são coladas sobre a camada de trás, em cima da marcação azul. As páginas",
              "seguintes mostram onde vai cada uma."]:
        c.drawString(MARGEM, y, t)
        y -= 12
    c.showPage()

    # ---- uma página por camada ----
    for k in range(n):
        pag += 1
        pecas, rot = avulsas_numeradas(r.avulsas[k], r.px_mm)
        cam = resumo["camadas"][k]
        passo = ("Base do quadro. Placa inteira, sem recorte interno." if k == 0 else
                 f"Cole sobre a camada {k:02d}." + (f" Tem {len(pecas)} peça{'s' if len(pecas) > 1 else ''} avulsa{'s' if len(pecas) > 1 else ''}: "
                                                    f"cole cada uma na marcação azul da camada {k:02d}." if pecas else " Peça única, presa pela moldura."))
        y = _cabecalho(c, f"Passo {k + 1} de {n}: camada {k + 1:02d}",
                       f"camada_{k + 1:02d}.svg · cor {cores[k].upper()} · {cam['pecas']} peça{'s' if cam['pecas'] != 1 else ''} · "
                       f"{_n(cam['corte_mm'] / 1000, 2)} m de corte", pag)
        c.setFont("Helvetica", 10)
        c.setFillColor(colors.HexColor("#111111"))
        c.drawString(MARGEM, y, passo)
        y -= 12
        h_max = (150 if pecas else 215) * mm
        h = _imagem(c, diagrama(r, k, hex_para_rgb(cores[k]), pecas, rot), MARGEM, y, LARG - 2 * MARGEM, h_max)
        y -= h + 10
        c.setFont("Helvetica", 8)
        c.setFillColor(colors.HexColor("#666666"))
        legenda = "Cor da camada = peça presa à moldura"
        if pecas:
            legenda += " · laranja = peça avulsa (numerada)"
        if k > 0:
            legenda += " · cinza claro = camada de trás"
        c.drawString(MARGEM, y, legenda)
        y -= 18
        if pecas:
            # tabela de avulsas em até 3 colunas
            c.setFont("Helvetica-Bold", 9.5)
            c.setFillColor(colors.HexColor("#111111"))
            c.drawString(MARGEM, y, "Avulsas: tamanho e posição do centro (a partir do canto superior esquerdo)")
            y -= 14
            col_w = (LARG - 2 * MARGEM) / 3
            por_col = max(1, int((y - 18 * mm) // 11))
            c.setFont("Helvetica", 8.5)
            for i, pc in enumerate(pecas[: por_col * 3]):
                cx = MARGEM + (i // por_col) * col_w
                cy = y - (i % por_col) * 11
                c.drawString(cx, cy, f"{pc['num']:>2}:  {_n(pc['w'], 1)} × {_n(pc['h'], 1)} mm   em x {_n(pc['x'])}, y {_n(pc['y'])} mm")
            if len(pecas) > por_col * 3:
                c.drawString(MARGEM, 18 * mm, f"... e mais {len(pecas) - por_col * 3} avulsas (veja o diagrama).")
        c.showPage()

    c.save()
    return buf.getvalue()

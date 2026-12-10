"""Os SVGs exportados pelo app: dimensões em mm, viewBox e cores de traço."""
import io
import re
import time
import xml.etree.ElementTree as ET
import zipfile

import pytest
from fastapi.testclient import TestClient

from backend import estado
from backend.main import app
from core.vetorizacao import COR_CORTE, COR_GRAVACAO, COR_MARCACAO
from testes.gerar_imagens import gerar

NS = "{http://www.w3.org/2000/svg}"


@pytest.fixture(scope="module")
def cliente():
    estado.modelo.iniciar = lambda: None  # estes testes usam só o modo tom
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def imagens(tmp_path_factory):
    a, b = gerar(str(tmp_path_factory.mktemp("img")))
    return {"paisagem": a, "figura": b}


def exportar(c, caminho, params, crop=None):
    iid = c.post("/api/imagem", files={"arquivo": ("t.png", open(caminho, "rb"), "image/png")}).json()["id"]
    pv = c.post("/api/preview", json={"imagem_id": iid, "params": params, "crop": crop}).json()
    jid = c.post("/api/exportar", json={"imagem_id": iid, "params": params, "nome": "teste", "crop": crop}).json()["id"]
    for _ in range(600):
        j = c.get(f"/api/exportar/{jid}").json()
        if j["estado"] != "rodando":
            break
        time.sleep(0.1)
    assert j["estado"] == "pronto", j
    z = zipfile.ZipFile(io.BytesIO(c.get(f"/api/exportar/{jid}/zip").content))
    return pv, j["resumo"], z


def perimetro(d):
    total = 0.0
    for sub in re.findall(r"M([^Z]+)Z", d):
        pts = [tuple(map(float, p.split(","))) for p in sub.replace("L", " ").split()]
        total += sum(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
                     for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return total


@pytest.mark.parametrize("nome,params", [
    ("paisagem", {"modo": "tom", "detectar_fundo": False, "largura": 200, "camadas": 6}),
    ("paisagem", {"modo": "tom", "detectar_fundo": False, "largura": 320, "camadas": 4, "pontes": True}),
    ("figura", {"modo": "tom", "detectar_fundo": True, "largura": 150, "camadas": 5}),
])
def test_svg_em_mm(cliente, imagens, nome, params):
    pv, resumo, z = exportar(cliente, imagens[nome], params)
    svgs = sorted(n for n in z.namelist() if n.endswith(".svg"))
    assert len(svgs) == params["camadas"]
    assert {"preview.png", "camadas_grid.png", "guia_montagem.pdf"} <= set(z.namelist())
    pdf = z.read("guia_montagem.pdf")
    assert pdf[:5] == b"%PDF-" and pdf.count(b"/Type /Page\n") == 1 + params["camadas"]  # resumo + 1 por camada
    ind = resumo["indicadores"]
    corte_total, tem_marcacao = 0.0, False
    for i, n in enumerate(svgs):
        raiz = ET.fromstring(z.read(n))
        w, h = raiz.get("width"), raiz.get("height")
        assert w.endswith("mm") and h.endswith("mm")
        W, H = float(w[:-2]), float(h[:-2])
        assert W == pytest.approx(params["largura"], abs=0.01)
        assert H == pytest.approx(ind["altura_mm"], abs=0.1)
        assert raiz.get("viewBox") == f"0 0 {W:.2f} {H:.2f}"  # 1 unidade = 1 mm
        paths = raiz.findall(f"{NS}path")
        assert {p.get("stroke") for p in paths} <= {COR_CORTE, COR_MARCACAO}
        assert all(p.get("fill") == "none" for p in paths)
        corte = [p for p in paths if p.get("stroke") == COR_CORTE]
        assert len(corte) == 1
        tem_marcacao |= any(p.get("stroke") == COR_MARCACAO for p in paths)
        for x, y in re.findall(r"(-?[\d.]+),(-?[\d.]+)", corte[0].get("d")):
            assert -0.01 <= float(x) <= W + 0.01 and -0.01 <= float(y) <= H + 0.01
        per = perimetro(corte[0].get("d"))
        assert per == pytest.approx(resumo["camadas"][i]["corte_mm"], rel=0.01)
        corte_total += per
        txt = raiz.find(f"{NS}text")
        assert txt.get("fill") == COR_GRAVACAO and txt.text == f"C{i + 1:02d}/{len(svgs):02d}"
    # camada 1 é a placa inteira: um retângulo do tamanho do quadro
    assert perimetro(ET.fromstring(z.read(svgs[0])).find(f"{NS}path").get("d")) == pytest.approx(2 * (W + H), rel=0.01)
    assert ind["corte_m"] == pytest.approx(corte_total / 1000, abs=0.02)
    if not params.get("pontes"):
        assert tem_marcacao == (ind["avulsas"] > 0)
    # o preview (3 px/mm) tem que bater com a exportação no tamanho e ficar perto no corte
    assert pv["indicadores"]["largura_mm"] == pytest.approx(ind["largura_mm"], abs=0.5)
    assert pv["indicadores"]["altura_mm"] == pytest.approx(ind["altura_mm"], abs=0.5)
    assert pv["indicadores"]["corte_m"] == pytest.approx(ind["corte_m"], rel=0.15)


def test_recorte_muda_a_proporcao(cliente, imagens):
    """Recortar metade da largura: o quadro continua com a largura pedida e a altura dobra."""
    params = {"modo": "tom", "detectar_fundo": False, "largura": 200, "camadas": 4}
    _, inteiro, _ = exportar(cliente, imagens["paisagem"], params)
    pv, meio, z = exportar(cliente, imagens["paisagem"], params, crop=[0.25, 0.0, 0.5, 1.0])
    assert pv["px_fonte"] == [700, 1000]
    assert meio["indicadores"]["largura_mm"] == pytest.approx(200, abs=0.01)
    assert meio["indicadores"]["altura_mm"] == pytest.approx(2 * inteiro["indicadores"]["altura_mm"], rel=0.01)
    raiz = ET.fromstring(z.read("camada_01.svg"))
    assert raiz.get("width") == "200.00mm"
    r = cliente.post("/api/preview", json={"imagem_id": "x", "params": params, "crop": [0.5, 0.5, 0.9, 0.9]})
    assert r.status_code == 400


def test_presets(cliente):
    cfg = cliente.get("/api/presets").json()
    ids = [p["id"] for p in cfg["presets"]]
    assert ids == ["paisagem", "retrato", "personagem", "pet", "ilustracao"]
    chaves = {frozenset(p["valores"]) for p in cfg["presets"]}
    assert len(chaves) == 1  # todo preset preenche os mesmos campos: trocar de um pro outro não deixa resto


def test_erros_claros(cliente):
    r = cliente.post("/api/preview", json={"imagem_id": "nao-existe", "params": {}})
    assert r.status_code == 404 and "Envie a imagem de novo" in r.json()["erro"]
    r = cliente.post("/api/imagem", files={"arquivo": ("x.txt", b"nao sou imagem", "text/plain")})
    assert r.status_code == 400 and "imagem" in r.json()["erro"]

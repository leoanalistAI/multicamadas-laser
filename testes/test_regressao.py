"""O CLI refatorado (core/) tem que gerar os mesmos SVGs do script original."""
import os
import runpy
import sys

import cv2
import pytest

from testes.gerar_imagens import gerar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIGINAL = os.path.join(RAIZ, "testes", "original", "multicamadas_original.py")
NOVO = os.path.join(RAIZ, "multicamadas.py")

CASOS = [
    ("paisagem", ["--sem-fundo"]),
    ("paisagem", ["--sem-fundo", "--pontes", "--camadas", "5"]),
    ("paisagem", ["--sem-fundo", "--inverter", "--largura", "150", "--min-detalhe", "2"]),
    ("figura", []),
    ("figura", ["--camadas", "4", "--moldura", "6", "--ilha-min", "10"]),
]


def rodar(script, args, monkeypatch):
    monkeypatch.setattr(sys, "argv", [script] + args)
    cv2.setRNGSeed(0)
    runpy.run_path(script, run_name="__main__")


@pytest.fixture(scope="session")
def imagens(tmp_path_factory):
    a, b = gerar(str(tmp_path_factory.mktemp("img")))
    return {"paisagem": a, "figura": b}


@pytest.mark.parametrize("nome,extra", CASOS)
def test_svgs_identicos(nome, extra, imagens, tmp_path, monkeypatch):
    args = [imagens[nome], "--px-mm", "4"] + extra
    rodar(ORIGINAL, args + ["--saida", str(tmp_path / "a")], monkeypatch)
    rodar(NOVO, args + ["--saida", str(tmp_path / "b")], monkeypatch)
    svgs = sorted(f for f in os.listdir(tmp_path / "a") if f.endswith(".svg"))
    assert svgs and svgs == sorted(f for f in os.listdir(tmp_path / "b") if f.endswith(".svg"))
    for f in svgs:
        assert (tmp_path / "a" / f).read_text() == (tmp_path / "b" / f).read_text(), f
    for png in ["preview.png", "preview_cores.png", "camadas_grid.png"]:
        assert (tmp_path / "a" / png).read_bytes() == (tmp_path / "b" / png).read_bytes(), png

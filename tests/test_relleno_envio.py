"""Relleno de envío: tramos verificados, sin prometer envío gratis."""
import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("build", REPO / "scripts" / "build.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)


def test_relleno_envio_pagina_honesta(tmp_path):
    summary = B.build_site(tmp_path)
    page = (tmp_path / "relleno-envio" / "index.html").read_text(encoding="utf-8")
    assert "no promete envío gratis" in page
    assert "ni acumulación" in page
    for tramo in ("Menos de MX$100", "MX$100 a 199.99", "MX$200 a 299.99"):
        assert tramo in page
    assert "Verificado" in page
    assert "envío gratis asegurado" not in page
    assert 'id="me-faltan"' in page
    assert "Me faltan MX$" in page
    assert "Sin asumir ningún umbral de envío" in page
    assert "data-falta-price=" in page
    assert summary["pages"] == 490

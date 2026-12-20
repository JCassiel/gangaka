"""Ahora entra en tu presupuesto (loop 20 dic 2026): local-first.

Solo cruza si precio verificado anterior (misma tienda, verificación
más reciente) estaba sobre el presupuesto guardado y el actual queda
dentro; línea oculta sin presupuesto o sin cruces.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_linea_oculta_y_cruce_honesto():
    home = (REPO / "src/templates/index.html").read_text(encoding="utf-8")
    js = (REPO / "src/templates/main.js").read_text(encoding="utf-8")
    assert "data-entra-presupuesto hidden" in home
    assert "gangaka:presupuesto-v1" in js
    assert "prev.price > presupuestoGuardado && cur.price <= presupuestoGuardado" in js
    assert "(prev.store || \"\") !== cur.store" in js
    assert "cur.date <= prev.date" in js
    assert "ahora entra en tu presupuesto" in js
    assert "onlyEntra && !entraPresupuesto[cardSlug(card)]" in js

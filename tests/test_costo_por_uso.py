"""Calculadora de costo por uso (loop 19 dic 2026, idea Codex adaptada
a MXN): solo con precio verificado de monto único, valor por defecto
renderizado en servidor, sin tocar el enlace de afiliado."""

import pytest

import build as B


def _product(amount=1560.0, status="verified", currency="MXN"):
    return {"price": {"status": status, "amount": amount, "currency": currency}}


def test_costo_por_uso_default_3_usos():
    html = B.cost_per_use_html(_product())
    # 1560 / (52*3) = 10 MXN por uso
    assert "$10 MXN" in html
    assert 'data-amount="1560.0"' in html
    assert "data-cpu-slider" in html
    assert "COSTO POR USO" in html


def test_costo_por_uso_solo_verificado():
    assert B.cost_per_use_html(_product(status="pending")) == ""
    assert B.cost_per_use_html(_product(amount=None)) == ""


def test_costo_por_uso_en_ficha(tmp_path):
    out = tmp_path / "site"
    B.build_site(out)
    fichas = list((out / "producto").glob("*/index.html"))
    assert fichas
    con_calc = [
        f for f in fichas
        if "COSTO POR USO" in f.read_text(encoding="utf-8")
    ]
    assert con_calc, "ninguna ficha muestra la calculadora"


def _alt(pid, amount, category="audio", source_date="2026-12-19"):
    return {"id": pid, "category": category,
            "price": {"status": "verified", "amount": amount,
                      "currency": "MXN", "source_date": source_date}}


def test_costo_por_uso_frente_a_alternativas():
    prod = _alt("este", 1560.0)
    pool = [prod, _alt("a", 2000.0), _alt("b", 2400.0),
            _alt("barato-accesorio", 100.0),  # fuera de banda 0.5x-2x
            _alt("otra-cat", 2200.0, category="pc"),
            _alt("vieja", 2200.0, source_date="2026-10-01")]  # >30 días
    html = B.cost_per_use_html(prod, pool)
    # Mediana de 2000/2400 = 2200; (2200-1560)/156 = 4.10 menos por uso
    assert "menos por uso que la mediana de 2 alternativas" in html
    assert "$4.10 MXN" in html
    assert 'data-median="2200' in html
    assert "Compara precios, no calidad ni duración" in html
    # Sin >=2 comparables frescas: sin línea de comparación
    assert "data-median" not in B.cost_per_use_html(prod, [prod, _alt("a", 2000.0)])
    assert "data-median" not in B.cost_per_use_html(prod)


def test_calculadora_inversa_objetivo_editable():
    html = B.cost_per_use_html(_product())  # MX$1,560
    # Para MX$10 por uso: ceil(1560/10)=156 veces; a 3/semana, 52 semanas
    assert "data-cpu-target" in html and 'value="10"' in html
    assert "156 veces" in html and "52 semanas" in html
    assert "¿Cuántas veces usarlo" in html


def test_limite_de_usos_precio_maximo_personal():
    # Astra 6.3 Light 20 dic: 156 usos x MX$10 = tope MX$1,560 local.
    prod = _alt("este", 2000.0)
    html = B.cost_per_use_html(prod)
    assert "Tu límite" in html and 'value="156" data-cpu-planned' in html
    assert "tu precio máximo es" in html and "$1,560 MXN" in html
    assert "$440 MXN por encima de tu tope" in html
    assert 'href="/categoria/audio/?utm_source=ficha' in html
    assert "hidden>Ver gangas" not in html  # encima: enlace visible
    barato = B.cost_per_use_html(_alt("este", 1000.0))
    assert "$560 MXN por debajo de tu tope" in barato
    assert "hidden>Ver gangas" in barato  # debajo: sin empujar a otra ganga
    # Inválido honesto en JS, sin prometer baja ni calidad.
    assert "Ingresa usos y un objetivo mayor a cero" in html


def test_precio_para_que_convenga_brecha_y_meta():
    # Astra+Gemini 20 dic: brecha pesos + % hacia arriba, meta no pronóstico.
    html = B.cost_per_use_html(_alt("este", 2000.0))  # tope 1560, brecha 440 = 22%
    assert "Precio para que convenga: $1,560 MXN" in html
    assert "tendría que bajar $440 MXN (−22% sobre el último precio verificado (19 dic 2026))" in html
    assert "no un pronóstico: nada indica que vaya a bajar" in html
    assert "data-cpu-gap" in html
    barato = B.cost_per_use_html(_alt("este", 1000.0))
    assert "Ya cumple tu objetivo por uso." in barato
    exacto = B.cost_per_use_html(_alt("este", 1560.0))
    assert "Está justo en tu límite." in exacto


@pytest.mark.parametrize(("source_date", "description"), [
    ("2026-12-02", "último precio verificado (2 dic 2026)"),
    ("2026-12-21", "último precio verificado (21 dic 2026)"),
    (None, "último precio verificado"),
])
def test_calculadora_usa_fecha_de_la_observacion(source_date, description):
    html = B.cost_per_use_html(_alt("este", 2000.0, source_date=source_date))
    assert f'data-price-description="{description}"' in html
    assert f"El {description} queda $440 MXN por encima de tu tope" in html
    assert f"sobre el {description}" in html
    assert f"Estimación con el {description}." in html
    assert "verificado de hoy" not in html


def test_calculadora_colapsada_con_gancho_visible():
    # Compresión 390px (AntiGravity 20 dic): details cerrado con la
    # cifra en el resumen; controles dentro, nada borrado.
    html = B.cost_per_use_html(_product())
    assert '<details class="cpu-box"><summary>' in html
    resumen = html.split("</summary>")[0]
    assert "COSTO POR USO" in resumen and "$10 MXN" in resumen
    assert "data-cpu-slider" in html and "Tu límite" in html
    assert "precio objetivo en «Define tu precio ideal»" in html

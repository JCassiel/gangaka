import importlib.util
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location("build",ROOT/"scripts/build.py")
B=importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
def test_cupones_en_corto_honesto():
    html=B.coupons_quick_html([
        {"source_date":"2026-12-02","valid_until":None},
        {"source_date":"2026-12-20","valid_until":"2999-01-01"}])
    assert "2 promos" in html and "2026-12-20" in html and "1 sin vigencia" in html
    assert B.coupons_quick_html([])==""
    assert "{{{ coupons_quick_html }}}" in (ROOT/"src/templates/cupones.html").read_text()
def test_cupones_enlaza_rebajas_enero():
    html=(ROOT/"src/templates/cupones.html").read_text()
    assert "/blog/rebajas-enero-mexico-porcentaje-inflado-guia-2027/?utm_source=cupones" in html
def test_hoy_enlaza_cupones_y_rebajas():
    html=(ROOT/"src/templates/hoy.html").read_text()
    assert "/cupones/?utm_source=hoy" in html
    assert "/blog/rebajas-enero-mexico-porcentaje-inflado-guia-2027/?utm_source=hoy" in html
def test_cupones_en_corto_avisa_revision_vieja():
    html=B.coupons_quick_html([{"source_date":"2026-12-02","valid_until":None}])
    assert "más de dos" in html and "/hoy/?utm_source=cupones" in html
    fresh=B.coupons_quick_html([{"source_date":B.hoy_mexico(),"valid_until":None}])
    assert "más de dos" not in fresh
def test_cupones_vence_pronto_solo_con_vigencia_verificada():
    from datetime import date, timedelta
    pronto=(date.fromisoformat(B.hoy_mexico())+timedelta(days=2)).isoformat()
    html=B.coupons_quick_html([
        {"source_date":B.hoy_mexico(),"valid_until":pronto},
        {"source_date":B.hoy_mexico(),"valid_until":None}])
    assert "1 vence en 3 días o menos" in html
    assert "t.me/gangakaoficial?utm_source=cupones" in html
    sin=B.coupons_quick_html([{"source_date":B.hoy_mexico(),"valid_until":None}])
    assert "en 3 días o menos" not in sin

def test_cupones_combina_con_hoy_sin_promesa():
    html=B.coupons_quick_html([{"source_date":B.hoy_mexico(),"valid_until":None}])
    assert "utm_medium=en-corto-combina" in html and "podría no aplicar" in html


def test_cupones_tienda_en_corto_sin_urgencia_inventada():
    html=B.coupon_store_quick_html("Mercado Libre",[
        {"store":"mercadolibre-mx","source_date":"2026-12-02","valid_until":None},
        {"store":"mercadolibre-mx","source_date":"2026-12-02","valid_until":None}])
    assert "2 promos listadas de Mercado Libre" in html
    assert "2026-12-02" in html and "2 sin vigencia confirmada" in html
    assert "termina" not in html and "usado hace" not in html.lower()
    assert B.coupon_store_quick_html("X",[])==""
def test_cupones_tienda_termina_solo_con_vigencia():
    from datetime import date, timedelta
    pronto=(date.fromisoformat(B.hoy_mexico())+timedelta(days=3)).isoformat()
    html=B.coupon_store_quick_html("AliExpress",[
        {"store":"aliexpress","source_date":B.hoy_mexico(),"valid_until":pronto}])
    assert "1 promo listada de AliExpress" in html
    assert "termina en 3 días" in html


def test_hoy_intro_verificadas_hoy_solo_fecha_real():
    hoy=B.hoy_mexico()
    items=[{"verified":hoy},{"verified":"2026-12-02"}]
    txt=B.hoy_intro_text(items[:1],items,hoy)
    assert "1 verificada hoy" in txt and "verificadas en los últimos 7 días" in txt
    sin=B.hoy_intro_text(items[:1],[{"verified":"2026-12-02"}],hoy)
    assert "verificada hoy" not in sin and "verificadas hoy" not in sin


def test_hoy_intro_diversidad_solo_de_la_seleccion():
    hoy=B.hoy_mexico()
    picks=[{"verified":hoy,"category":"audio","store":"Amazon MX"},
           {"verified":hoy,"category":"relojes","store":"Mercado Libre"},
           {"verified":hoy,"category":"audio","store":"Amazon MX"}]
    txt=B.hoy_intro_text(picks,picks,hoy)
    assert "3 productos de 2 categorías en 2 tiendas elegidos" in txt
    sin=B.hoy_intro_text([{"verified":hoy}],[{"verified":hoy}],hoy)
    assert "categorías en" not in sin


def test_hoy_intro_rango_precios_solo_seleccion():
    hoy=B.hoy_mexico()
    picks=[{"verified":hoy,"price":199.5},{"verified":hoy,"price":1299.0},
           {"verified":hoy,"price":"sin precio"}]
    txt=B.hoy_intro_text(picks,picks,hoy)
    assert "con precios de MX$199.50 a MX$1,299.00 elegidos" in txt
    igual=B.hoy_intro_text([{"verified":hoy,"price":100.0}]*2,picks,hoy)
    assert "con precios de" not in igual
    uno=B.hoy_intro_text([{"verified":hoy,"price":100.0}],picks,hoy)
    assert "con precios de" not in uno


def test_hoy_intro_en_minimo_solo_con_atmin_real():
    hoy=B.hoy_mexico()
    picks=[{"verified":hoy,"price":100.0,"atMin":True},
           {"verified":hoy,"price":200.0,"atMin":True},
           {"verified":hoy,"price":300.0,"atMin":False}]
    txt=B.hoy_intro_text(picks,picks,hoy)
    assert "2 en su mínimo observado elegidos" in txt
    sin=B.hoy_intro_text([{"verified":hoy,"price":100.0}],picks,hoy)
    assert "en su mínimo observado" not in sin


def test_hoy_intro_bajo_500_solo_seleccion_verificada():
    hoy=B.hoy_mexico()
    picks=[{"verified":hoy,"price":199.0},{"verified":hoy,"price":499.99},
           {"verified":hoy,"price":500.0},{"verified":hoy,"price":"x"}]
    txt=B.hoy_intro_text(picks,picks,hoy)
    assert "2 de los 4 cuestan menos de MX$500." in txt
    sin=B.hoy_intro_text([{"verified":hoy,"price":900.0}],picks,hoy)
    assert "cuestan menos de MX$500" not in sin


def test_hoy_share_text_minimo_solo_con_atmin_real():
    picks=[{"name":"A","price":100.0,"atMin":True},
           {"name":"B","price":200.0,"atMin":True},
           {"name":"C","price":300.0}]
    txt=B.hoy_share_text(picks,"gangaka.com")
    assert "2 en su mínimo observado" in txt
    assert "A MX$100.00" in txt and "utm_campaign=hoy" in txt
    sin=B.hoy_share_text([{"name":"A","price":100.0}],"gangaka.com")
    assert "mínimo observado" not in sin


def test_hoy_share_text_bajo_500_solo_precio_real():
    picks=[{"name":"A","price":100.0},{"name":"B","price":900.0},
           {"name":"C","price":499.99}]
    txt=B.hoy_share_text(picks,"gangaka.com")
    assert "2 por menos de MX$500" in txt
    sin=B.hoy_share_text([{"name":"A","price":900.0}],"gangaka.com")
    assert "menos de MX$500" not in sin


def test_hoy_share_text_desde_precio_mas_barato_real():
    picks=[{"name":"A","price":900.0},{"name":"B","price":427.90}]
    txt=B.hoy_share_text(picks,"gangaka.com")
    assert "desde MX$427.90" in txt
    sin=B.hoy_share_text([{"name":"A","price":0}],"gangaka.com")
    assert "desde MX$" not in sin


def test_hoy_share_text_frescura_7d_solo_fechas_reales():
    picks=[{"name":"A","price":900.0,"verified":"2026-12-28"},
           {"name":"B","price":800.0,"verified":"2026-12-01"},
           {"name":"C","price":700.0}]
    txt=B.hoy_share_text(picks,"gangaka.com","2026-12-29")
    assert "1 verificada en 7 días" in txt
    sin=B.hoy_share_text(picks,"gangaka.com")
    assert "verificadas en 7 días" not in sin


def test_hoy_share_text_diversidad_real_seleccion():
    picks=[{"name":"A","price":900.0,"category":"audio","store":"amazon"},
           {"name":"B","price":800.0,"category":"hogar","store":"ml"},
           {"name":"C","price":700.0,"category":"audio","store":"amazon"}]
    assert "2 categorías en 2 tiendas" in B.hoy_share_text(picks,"gangaka.com")
    una=[{"name":"A","price":900.0,"category":"audio","store":"amazon"}]
    assert "categorías en" not in B.hoy_share_text(una,"gangaka.com")



def test_hoy_share_text_verificadas_hoy_solo_fecha_hoy():
    picks=[{"name":"A","price":900.0,"verified":"2026-12-29"},
           {"name":"B","price":800.0,"verified":"2026-12-29"},
           {"name":"C","price":700.0,"verified":"2026-12-28"}]
    txt=B.hoy_share_text(picks,"gangaka.com","2026-12-29")
    assert "2 verificadas hoy" in txt
    sin=B.hoy_share_text(picks,"gangaka.com","2026-12-30")
    assert "verificadas hoy" not in sin


def test_hoy_share_text_ahorro_conjunto_solo_historial_real():
    picks=[{"name":"A","price":900.0,"savingVsMax":100.50},
           {"name":"B","price":800.0,"savingVsMax":49.50},
           {"name":"C","price":700.0,"savingVsMax":0}]
    txt=B.hoy_share_text(picks,"gangaka.com")
    assert "ahorro conjunto MX$150.00 contra el máximo observado" in txt
    uno=B.hoy_share_text(picks[:1]+picks[2:],"gangaka.com")
    assert "ahorro conjunto" not in uno
    sin=B.hoy_share_text([{"name":"A","price":900.0}],"gangaka.com")
    assert "ahorro conjunto" not in sin


def test_hoy_intro_ahorro_conjunto_solo_historial_real():
    hoy = B.hoy_mexico()
    picks=[{"verified":hoy,"price":900.0,"savingVsMax":100.50},
           {"verified":hoy,"price":800.0,"savingVsMax":49.50},
           {"verified":hoy,"price":700.0,"savingVsMax":0}]
    txt=B.hoy_intro_text(picks,picks,hoy)
    assert "Entre todas suman MX$150.00 bajo el máximo observado" in txt
    uno=B.hoy_intro_text(picks[:1]+picks[2:],picks,hoy)
    assert "Entre todas suman" not in uno
    sin=B.hoy_intro_text([{"verified":hoy,"price":900.0}],picks,hoy)
    assert "Entre todas suman" not in sin


def test_hoy_intro_mas_barata_solo_precio_real():
    picks=[{"name":"Cara","price":900.0,"verified":"2026-12-29"},
           {"name":"Barata","price":427.90,"verified":"2026-12-29"}]
    txt=B.hoy_intro_text(picks,picks,"2026-12-29")
    assert "La más barata: Barata a MX$427.90" in txt
    sin=B.hoy_intro_text([{"name":"X","price":0,"verified":"2026-12-29"}],picks,"2026-12-29")
    assert "La más barata" not in sin


def test_hoy_intro_seleccion_verificadas_hoy_solo_picks():
    picks = [{"name": "A", "price": 900.0, "verified": "2026-12-29"},
             {"name": "B", "price": 500.0, "verified": "2026-12-20"}]
    txt = B.hoy_intro_text(picks, picks, "2026-12-29")
    assert "1 de la selección con precio revisado hoy" in txt
    sin = B.hoy_intro_text(picks[1:], picks, "2026-12-29")
    assert "de la selección con precio" not in sin


def test_hoy_share_text_mas_barata_con_nombre_solo_si_no_va_listada():
    picks=[{"name":"Cara","price":900.0},{"name":"Media","price":800.0},
           {"name":"Otra","price":700.0},{"name":"Barata","price":427.90}]
    assert "la más barata: Barata MX$427.90" in B.hoy_share_text(picks,"gangaka.com")
    ya=picks[3:]+picks[:2]
    assert "la más barata:" not in B.hoy_share_text(ya,"gangaka.com")



def test_hoy_intro_mas_barata_con_tienda_solo_registrada():
    picks=[{"name":"Barata","price":427.90,"store":"Amazon MX","category":"audio","verified":"2026-12-28"},
           {"name":"Cara","price":900.0,"store":"AliExpress","category":"setup","verified":"2026-12-28"}]
    assert "La más barata: Barata a MX$427.90 en Amazon MX." in B.hoy_intro_text(picks,picks,"2026-12-29")
    sin=[dict(picks[0],store=""),picks[1]]
    assert "MX$427.90 en" not in B.hoy_intro_text(sin,sin,"2026-12-29")


def test_hoy_share_text_mas_barata_con_tienda_solo_registrada():
    picks=[{"name":"Cara","price":900.0,"store":"AliExpress"},{"name":"Media","price":800.0},
           {"name":"Otra","price":700.0},{"name":"Barata","price":427.90,"store":"Amazon MX"}]
    assert "la más barata: Barata MX$427.90 en Amazon MX" in B.hoy_share_text(picks,"gangaka.com")
    sin=picks[:3]+[dict(picks[3],store="")]
    assert "MX$427.90 en" not in B.hoy_share_text(sin,"gangaka.com")


def test_hoy_intro_tiendas_revisadas_7_dias_solo_registradas():
    picks=[{"name":"A","price":900.0,"store":"Amazon MX","verified":"2026-12-28"},
           {"name":"B","price":800.0,"store":"AliExpress","verified":"2026-12-25"},
           {"name":"C","price":700.0,"store":"Mercado Libre","verified":"2026-12-01"}]
    assert "2 tiendas de la selección con precio revisado en 7 días (AliExpress, Amazon MX)." in B.hoy_intro_text(picks,picks,"2026-12-29")
    viejos=[dict(p,verified="2026-12-01") for p in picks]
    assert "tiendas de la selección" not in B.hoy_intro_text(viejos,viejos,"2026-12-29")


def test_hoy_share_tiendas_revisadas_7_dias_solo_registradas():
    picks=[{"name":"A","price":900.0,"store":"Amazon MX","verified":"2026-12-28"},
           {"name":"B","price":800.0,"store":"AliExpress","verified":"2026-12-25"},
           {"name":"C","price":700.0,"store":"Mercado Libre","verified":"2026-12-01"}]
    assert "2 tiendas con precio revisado en 7 días (AliExpress, Amazon MX)" in B.hoy_share_text(picks,"gangaka.com","2026-12-29")
    viejos=[dict(p,verified="2026-12-01") for p in picks]
    assert "tiendas con precio revisado" not in B.hoy_share_text(viejos,"gangaka.com","2026-12-29")


def test_hoy_tiendas_revisadas_intro_y_whatsapp_misma_fuente():
    picks=[{"name":"A","price":900.0,"store":"Amazon MX","verified":"2026-12-28"},
           {"name":"B","price":800.0,"store":"AliExpress","verified":"2026-12-25"},
           {"name":"C","price":700.0,"store":"Mercado Libre","verified":"2026-12-27"},
           {"name":"D","price":600.0,"store":"Liverpool","verified":"2026-12-26"}]
    n, detalle = B.tiendas_revisadas_7d(picks, "2026-12-29")
    assert n == 4 and detalle == ""
    assert "4 tiendas de la selección con precio revisado en 7 días." in B.hoy_intro_text(picks,picks,"2026-12-29")
    assert "4 tiendas con precio revisado en 7 días" in B.hoy_share_text(picks,"gangaka.com","2026-12-29")


def test_cupones_en_corto_whatsapp_junto_telegram():
    html=B.coupons_quick_html([{"source_date":B.hoy_mexico(),"valid_until":None}])
    assert "whatsapp.com/channel/0029Vb9jcg13AzNT0kwAMI0k?utm_source=cupones" in html
    assert "t.me/gangakaoficial?utm_source=cupones" in html

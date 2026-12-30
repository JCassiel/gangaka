"""v3.5.6 (30 dic 2026): canal de WhatsApp enlazado en superficies de
comunidad. Sin promesas de alertas personalizadas ni actividad inventada."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
WA = "https://whatsapp.com/channel/0029Vb9jcg13AzNT0kwAMI0k"

def _t(p): return (ROOT / p).read_text(encoding="utf-8")

def test_canal_en_header_footer_cazadores_noticias_hoy():
    for p in ["src/templates/partials/header.html",
              "src/templates/partials/footer.html",
              "src/templates/cazadores.html",
              "src/templates/news_index.html",
              "src/templates/hoy.html"]:
        html = _t(p)
        assert WA in html, p
        assert "utm_medium=whatsapp-channel" in html, p

def test_nota_cazadores_honesta_ambos_canales():
    html = _t("src/templates/cazadores.html")
    assert "canal de WhatsApp publicamos solo gangas verificadas" in html
    assert "no alertas personalizadas" in html

def test_hoy_distingue_compartir_de_seguir_canal():
    html = _t("src/templates/hoy.html")
    assert "Compartir por WhatsApp" in html
    assert "Seguir el canal de WhatsApp" in html

def test_canal_en_descubre_swipe_con_utm():
    html = _t("src/templates/descubre.html")
    assert f"{WA}?utm_source=descubre&utm_medium=whatsapp-channel" in html

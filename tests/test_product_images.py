"""Tests de fotos de producto: estándar 1200x900, ficha y og:image.

Regla: cada producto publicado tiene su foto real del listing oficial
en src/assets/productos/<id>.jpg (JPEG 1200x900, calidad 85, sin EXIF)
o está registrado en data/pending_photos.json con su motivo (fotos que
solo se pueden extraer del listing con una tarea de navegador).
"""

import json
import shutil
from pathlib import Path

import build as B

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
FIXTURE = (
    Path(__file__).resolve().parent
    / "fixtures" / "producto-ejemplo-1200x900.jpg"
)


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_imagenes_producto_estandar():
    """Publicado => foto 1200x900 o registro pendiente con motivo."""
    products = load("products.json")
    pending = {e["id"]: e for e in load("pending_photos.json")["pendientes"]}
    for p in products:
        if not B.is_publishable(p):
            continue
        image = p.get("image")
        if image is None:
            assert p["id"] in pending, (
                f"{p['id']}: publicado sin foto ni registro "
                "en pending_photos.json")
            entry = pending[p["id"]]
            assert entry.get("motivo"), f"{p['id']}: pendiente sin motivo"
            assert entry.get("listing_url"), (
                f"{p['id']}: pendiente sin listing_url")
            assert entry.get("como_conseguirla"), (
                f"{p['id']}: pendiente sin como_conseguirla")
            continue
        assert p["id"] not in pending, (
            f"{p['id']}: tiene foto pero sigue en pending_photos.json")
        path = B.PRODUCT_IMAGES_DIR / image
        assert path.is_file(), f"{p['id']}: falta {path}"
        assert path.read_bytes()[:2] == b"\xff\xd8", f"{p['id']}: no es JPEG"
        assert B.jpeg_dimensions(path) == (
            B.PRODUCT_IMAGE_WIDTH, B.PRODUCT_IMAGE_HEIGHT), (
            f"{p['id']}: debe medir 1200x900")
    # Sin entradas obsoletas en el registro.
    by_id = {p["id"]: p for p in products}
    for pid in pending:
        assert pid in by_id, (
            f"pending_photos.json: {pid} no existe en products.json")
        assert B.is_publishable(by_id[pid]), (
            f"pending_photos.json: {pid} ya no es publicable")
        assert by_id[pid].get("image") is None, (
            f"pending_photos.json: {pid} ya tiene foto")


def test_ficha_muestra_imagen_y_og(tmp_path, monkeypatch):
    """La ficha muestra <img> + og:image con foto, y el hueco sin ella."""
    data_dir = tmp_path / "data"
    shutil.copytree(DATA, data_dir)
    products = json.loads(
        (data_dir / "products.json").read_text(encoding="utf-8"))
    target = next(p for p in products if p["id"] == "nintendo-switch-2")
    target["image"] = "nintendo-switch-2.jpg"
    (data_dir / "products.json").write_text(
        json.dumps(products, indent=2, sort_keys=True, ensure_ascii=False)
        + "\n", encoding="utf-8")
    images_dir = tmp_path / "productos"
    images_dir.mkdir()
    # Copiar las fotos reales declaradas en products.json (31 a 1 dic 2026):
    # el build valida cada image declarado contra este directorio.
    for f in B.PRODUCT_IMAGES_DIR.glob("*.jpg"):
        shutil.copyfile(f, images_dir / f.name)
    shutil.copyfile(FIXTURE, images_dir / "nintendo-switch-2.jpg")
    monkeypatch.setattr(B, "DATA_DIR", data_dir)
    monkeypatch.setattr(B, "POSTS_DIR", data_dir / "posts")
    monkeypatch.setattr(B, "PRODUCT_IMAGES_DIR", images_dir)
    out = tmp_path / "site"
    summary = B.build_site(out)
    assert summary["pages"] == 114
    assert summary["posts"] == 16
    assert summary["drafts"] == 77  # listicle fitness + 7 fitness + 7 tech + 5 ronda 4 + 5 ronda 5 + 4 ronda 6 + 3 reservas + 1 Redmi Watch 6 + 3 reservas ronda 6 + 3 ronda 7 ML + 2 ronda 7 AE + 3 ronda 8 ML + 2 ronda 8 AE + 2 ronda 9 ML + 3 ronda 10 + 1 ronda 11 + 1 ronda 13 + 2 ronda 14 + 4 ronda 15 + 2 ronda 16 + 2 ronda 17 + 4 ronda 18 + 1 ronda 19 + 3 ronda 20 + 2 ronda 22 (2 dic) + 1 ronda 24 AE (Cove Pro, 2 dic)
    assert summary["products"] == 94
    ficha = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    assert (
        '<img class="product-image" src="/productos/nintendo-switch-2.jpg" '
        'alt="Nintendo Switch 2" width="1200" height="900"'
        in ficha)
    assert (
        '<meta property="og:image" content="https://gangaka.com/productos/'
        'nintendo-switch-2.jpg">' in ficha)
    assert '<meta property="og:image:width" content="1200">' in ficha
    assert '<meta property="og:image:height" content="900">' in ficha
    assert (out / "productos" / "nintendo-switch-2.jpg").is_file()
    # Un producto pendiente sigue mostrando el hueco reservado.
    ficha2 = (out / "producto" / "creatina-hs-hero-sport-creapure"
              / "index.html").read_text(encoding="utf-8")
    assert "product-media-slot" in ficha2
    assert "Imagen oficial pendiente" in ficha2
    assert "/productos/creatina-hs-hero-sport-creapure.jpg" not in ficha2

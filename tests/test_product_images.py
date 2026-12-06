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
    # Sin foto, la ficha muestra el hueco reservado (simulado en el
    # fixture: se quita la foto de la kettlebell antes del build).
    kettle = next(p for p in products if p["id"] == "kettlebell-12kg-hierro")
    kettle["image"] = None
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
    assert summary["pages"] == 412
    assert summary["posts"] == 171
    assert summary["drafts"] == 12  # 12 borradores: 1 guía P1-18 + 2 comparativas P1-21 + 6 juegos digitales (2 dic) + 1 noticia MANGMI (5 dic) + 1 noticia RG DDS (5 dic) + 1 listicle Top 5 audífonos (5 dic)
    assert summary["products"] == 172
    ficha = (out / "producto" / "nintendo-switch-2" / "index.html").read_text(
        encoding="utf-8")
    # La foto lleva el cache-buster ?v=<hash del contenido> (3 dic 2026).
    v_switch2 = B.file_hash(images_dir / "nintendo-switch-2.jpg")
    assert (
        '<img class="product-image" src="/productos/nintendo-switch-2.jpg?v='
        + v_switch2 + '" '
        'alt="Nintendo Switch 2" width="1200" height="900"'
        in ficha)
    assert (
        '<meta property="og:image" content="https://gangaka.com/productos/'
        'nintendo-switch-2.jpg">' in ficha)
    assert '<meta property="og:image:width" content="1200">' in ficha
    assert '<meta property="og:image:height" content="900">' in ficha
    assert (out / "productos" / "nintendo-switch-2.jpg").is_file()
    # La creatina ya tiene foto (2 dic 2026): su ficha muestra la imagen
    # real + og:image, no el hueco.
    ficha2 = (out / "producto" / "creatina-hs-hero-sport-creapure"
              / "index.html").read_text(encoding="utf-8")
    v_creatina = B.file_hash(images_dir / "creatina-hs-hero-sport-creapure.jpg")
    assert (
        '<img class="product-image" src="/productos/creatina-hs-hero-sport-creapure.jpg?v='
        + v_creatina + '" '
        'alt="Creatina HS Hero Sport Creapure 330 g" width="1200" height="900"'
        in ficha2)
    assert (
        '<meta property="og:image" content="https://gangaka.com/productos/'
        'creatina-hs-hero-sport-creapure.jpg">' in ficha2)
    # Sin foto, la ficha sigue mostrando el hueco reservado.
    ficha3 = (out / "producto" / "kettlebell-12kg-hierro"
              / "index.html").read_text(encoding="utf-8")
    assert "product-media-slot" in ficha3
    assert "Imagen oficial pendiente" in ficha3
    assert "/productos/kettlebell-12kg-hierro.jpg" not in ficha3


def test_fotos_reencuadradas_con_margen():
    """Pulido 3 dic 2026: Q20i y N70 sangraban fuera del marco (el CSS
    muestra el archivo completo con contain 4:3, así que el recorte
    venía del archivo). Tras el re-encuadre con margen blanco, el
    producto ya no toca los bordes superior ni laterales."""
    from PIL import Image

    for name in ("soundcore-q20i.jpg", "qcy-melobuds-n70.jpg"):
        path = REPO / "src" / "assets" / "productos" / name
        im = Image.open(path).convert("RGB")
        assert im.size == (1200, 900)
        px = im.load()

        def dark(x, y):
            r, g, b = px[x, y]
            return r < 200 or g < 200 or b < 200

        top = sum(1 for x in range(1200) if dark(x, 0)) / 1200
        left = sum(1 for y in range(900) if dark(0, y)) / 900
        right = sum(1 for y in range(900) if dark(1199, y)) / 900
        assert top == 0, f"{name}: el producto toca el borde superior"
        assert left == 0, f"{name}: el producto toca el borde izquierdo"
        assert right == 0, f"{name}: el producto toca el borde derecho"


def test_cache_buster_foto_cambia_con_el_archivo(tmp_path, monkeypatch):
    """Cache-buster ?v=<hash> (3 dic 2026): la URL de la foto lleva el
    hash del contenido y cambia si cambia el archivo, para que ningún
    caché sirva la foto vieja tras un re-encuadre. Sin archivo, la URL
    va sin versión (no rompe con datos ficticios)."""
    images_dir = tmp_path / "productos"
    images_dir.mkdir()
    img = images_dir / "ejemplo.jpg"
    img.write_bytes(b"\xff\xd8\xff\xe0" + b"a" * 100)
    monkeypatch.setattr(B, "PRODUCT_IMAGES_DIR", images_dir)
    url1 = B.product_image_url("ejemplo.jpg")
    assert url1.startswith("/productos/ejemplo.jpg?v=")
    assert len(url1.split("?v=")[1]) == 8
    assert B.product_image_version("ejemplo.jpg") == url1.split("/productos/")[1]
    img.write_bytes(b"\xff\xd8\xff\xe0" + b"b" * 100)
    url2 = B.product_image_url("ejemplo.jpg")
    assert url2.startswith("/productos/ejemplo.jpg?v=")
    assert url2 != url1
    assert B.product_image_url("inexistente.jpg") == "/productos/inexistente.jpg"
    assert B.product_image_version("inexistente.jpg") == "inexistente.jpg"

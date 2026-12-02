#!/usr/bin/env python3
"""Estandariza la foto de un producto de Gangaka.

Uso:
    python3 scripts/standardize_product_image.py <imagen-origen> <product-id>

Origen: la foto principal del listing oficial, descargada con curl
desde la URL que devuelve la tarea de navegador (pictures[0].url de
la API de Mercado Libre, og:image de la ficha, o imagen principal de
la ficha de AliExpress). Nunca una foto genérica de stock ni generada.

Qué hace:
- Recorta al centro a 4:3 (sin deformar), redimensiona a 1200x900.
- Guarda JPEG calidad 85 sin EXIF en src/assets/productos/<id>.jpg.
- Verifica las dimensiones finales con build.jpeg_dimensions.

Después de estandarizar: poner "image": "<id>.jpg" en data/products.json
y quitar la entrada del producto en data/pending_photos.json.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build as B

try:
    from PIL import Image
except ImportError:
    print("falta Pillow: pip install --break-system-packages pillow")
    raise SystemExit(1)


def standardize(src: Path, product_id: str) -> Path:
    """Recorta a 4:3, redimensiona a 1200x900 y guarda JPEG q85 sin EXIF."""
    if not B.SLUG_RE.match(product_id or ""):
        raise ValueError(f"product-id inválido: {product_id!r}")
    if not src.is_file():
        raise ValueError(f"no existe la imagen de origen: {src}")
    dest_dir = B.PRODUCT_IMAGES_DIR
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{product_id}.jpg"
    with Image.open(src) as img:
        img = img.convert("RGB")
        w, h = img.size
        target = 4 / 3
        if w / h > target:  # demasiado ancha: recortar los lados
            nw = int(h * target)
            x = (w - nw) // 2
            img = img.crop((x, 0, x + nw, h))
        else:  # demasiado alta: recortar arriba y abajo
            nh = int(w / target)
            y = (h - nh) // 2
            img = img.crop((0, y, w, y + nh))
        img = img.resize(
            (B.PRODUCT_IMAGE_WIDTH, B.PRODUCT_IMAGE_HEIGHT), Image.LANCZOS)
        # Sin exif= : Pillow no guarda EXIF.
        img.save(dest, "JPEG", quality=85, optimize=True)
    dims = B.jpeg_dimensions(dest)
    if dims != (B.PRODUCT_IMAGE_WIDTH, B.PRODUCT_IMAGE_HEIGHT):
        raise ValueError(f"dimensiones finales incorrectas: {dims}")
    with Image.open(dest) as check:
        if check.getexif():
            raise ValueError("la imagen final aún tiene EXIF")
    return dest


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 2:
        print(__doc__)
        return 2
    dest = standardize(Path(args[0]), args[1])
    print(f"OK: {dest} (1200x900, JPEG q85, sin EXIF)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

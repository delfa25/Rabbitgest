import uuid
from io import BytesIO
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import Settings

_ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
_MAX_DIMENSION = 1600
Image.MAX_IMAGE_PIXELS = 25_000_000  # protège contre les bombes de décompression


def _elevage_upload_dir(elevage_id: uuid.UUID, settings: Settings) -> Path:
    base = Path(settings.upload_dir).resolve()
    target = (base / str(elevage_id)).resolve()
    if not target.is_relative_to(base):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Chemin d'upload invalide")
    target.mkdir(parents=True, exist_ok=True)
    return target


def resolve_photo_path(
    elevage_id: uuid.UUID, filename: str, settings: Settings
) -> Path:
    base = Path(settings.upload_dir).resolve()
    target = (base / str(elevage_id) / filename).resolve()
    if not target.is_relative_to(base) or target.parent != (base / str(elevage_id)).resolve():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Photo introuvable")
    return target


async def save_sanitized_photo(
    file: UploadFile, elevage_id: uuid.UUID, settings: Settings
) -> str:
    """Valide les magic bytes, ré-encode en WebP sans EXIF et stocke sous nom aléatoire."""
    raw = await file.read(settings.max_upload_bytes + 1)
    if not raw:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Fichier image vide")
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"Image trop volumineuse (max {settings.max_upload_bytes // (1024 * 1024)} Mio)",
        )

    try:
        with Image.open(BytesIO(raw)) as probe:
            if probe.format not in _ALLOWED_FORMATS:
                raise HTTPException(
                    status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    "Format non supporté (JPEG, PNG ou WebP uniquement)",
                )
            probe.verify()

        with Image.open(BytesIO(raw)) as img:
            oriented = ImageOps.exif_transpose(img)
            target_mode = "RGBA" if oriented.mode == "RGBA" else "RGB"
            cleaned = oriented.convert(target_mode)
            cleaned.thumbnail((_MAX_DIMENSION, _MAX_DIMENSION))
            output = BytesIO()
            # Sauvegarde sans métadonnées EXIF/XMP/GPS
            cleaned.save(output, format="WEBP", quality=85)
    except HTTPException:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            "Fichier image invalide ou corrompu",
        ) from None

    filename = f"{uuid.uuid4().hex}.webp"
    dest = _elevage_upload_dir(elevage_id, settings) / filename
    dest.write_bytes(output.getvalue())
    return filename


def delete_photo_file(
    elevage_id: uuid.UUID, filename: str | None, settings: Settings
) -> None:
    if not filename:
        return
    path = resolve_photo_path(elevage_id, filename, settings)
    if path.is_file():
        path.unlink()

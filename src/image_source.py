"""Módulo selector y gestor de fuentes de imágenes con contingencia (fallback)."""

import io
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from twscrape import AccountsPool
import httpx

from src.image_composer import (
    load_and_sanitize_image,
    compute_image_hash,
    analyze_image_metrics,
)
from src.x_scraper import (
    get_user_timeline_image_candidates,
    download_image_bytes,
)

VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


# ==========================================
# FUNCIONES DE FX-TWITTER (SIN COOKIES)
# ==========================================

async def get_recent_tweet_ids_from_fxtwitter(handle: str, count: int = 5) -> List[str]:
    """Obtiene los IDs de los tweets más recientes de un usuario vía FxTwitter."""
    clean_handle = handle.lstrip('@')
    url = f"https://api.fxtwitter.com/2/profile/{clean_handle}/statuses"
    params = {"count": count}
    headers = {"User-Agent": "dusalecuador1984_meme_bot/1.0"}

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, headers=headers, timeout=15)
            response.raise_for_status()
            data = response.json()

            if data.get("code") != 200:
                print(f"[FX_TWITTER] Error lógico al consultar timeline de @{clean_handle}: {data.get('message', 'Código desconocido')}")
                return []

            results = data.get("results", [])
            tweet_ids = [str(tweet["id"]) for tweet in results if "id" in tweet]
            return tweet_ids
    except Exception as exc:
        print(f"[FX_TWITTER] Excepción al obtener timeline de @{clean_handle}: {exc}")
        return []


async def get_images_from_fxtwitter(tweet_id: str) -> List[str]:
    """Obtiene las URLs de las imágenes de un tweet usando la API pública de FxTwitter."""
    url = f"https://api.fxtwitter.com/2/status/{tweet_id}"
    headers = {"User-Agent": "dusalecuador1984_meme_bot/1.0"}
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()

            if data.get("code") != 200:
                return []

            tweet_data = data.get("status", data.get("tweet", {}))
            if "media" in tweet_data:
                photos = tweet_data["media"].get("photos", [])
                return [photo["url"] for photo in photos]
            return []
    except Exception as exc:
        print(f"[FX_TWITTER] Error al obtener imágenes del tweet {tweet_id}: {exc}")
        return []


# ==========================================
# FALLBACK LOCAL
# ==========================================

def select_local_image_fallback(
    images_dir: Path,
    used_hashes: List[str],
) -> Tuple[bytes, str, Dict[str, Any]]:
    """Selecciona una imagen del catálogo local cuando X no está disponible."""
    image_files = sorted([
        f for f in images_dir.iterdir()
        if f.is_file() and f.suffix.lower() in VALID_EXTENSIONS
    ])

    if not image_files:
        raise FileNotFoundError(f"Catálogo local vacío. No hay imágenes en: {images_dir}")

    used_set = set(used_hashes)

    # Buscar imagen no utilizada
    for img_path in image_files:
        raw_bytes = img_path.read_bytes()
        img_hash = compute_image_hash(raw_bytes)
        if img_hash not in used_set:
            return raw_bytes, img_hash, {
                "source_type": "local_fallback",
                "source_file": img_path.name,
                "source_author": "archivo_local",
                "source_license": "autorizada_local",
            }

    # Si todas fueron utilizadas, reciclar AL AZAR
    recycled_path = random.choice(image_files)
    recycled_bytes = recycled_path.read_bytes()
    recycled_hash = compute_image_hash(recycled_bytes)
    print(f"[IMAGE_SOURCE] Catálogo agotado. Reciclando imagen al azar: {recycled_path.name}")
    
    return recycled_bytes, recycled_hash, {
        "source_type": "local_fallback",
        "source_file": recycled_path.name,
        "source_author": "archivo_local",
        "source_license": "autorizada_local_reciclada",
    }


# ==========================================
# ORQUESTADOR PRINCIPAL DE IMÁGENES
# ==========================================

async def acquire_image_with_fallback(
    pool: Optional[AccountsPool],
    active_usernames: List[str],
    used_hashes: List[str],
    local_images_dir: Path,
    force_fallback: bool = False,
) -> Tuple[bytes, str, Dict[str, Any]]:
    """Obtiene una imagen usando FxTwitter, luego twscrape, o el catálogo local."""
    used_set = set(used_hashes)

    # 1. INTENTO CON FXTWITTER (Sin cookies, sin cuentas)
    if not force_fallback and active_usernames:
        shuffled_users = list(active_usernames)
        random.shuffle(shuffled_users)

        for username in shuffled_users:
            print(f"[FX_TWITTER] Buscando tweets recientes de @{username}...")
            tweet_ids = await get_recent_tweet_ids_from_fxtwitter(username, count=5)
            
            if not tweet_ids:
                continue

            for tweet_id in tweet_ids:
                image_urls = await get_images_from_fxtwitter(tweet_id)
                for image_url in image_urls:
                    try:
                        async with httpx.AsyncClient() as client:
                            resp = await client.get(image_url, timeout=15)
                            resp.raise_for_status()
                            raw_bytes = resp.content
                            img_hash = compute_image_hash(raw_bytes)
                            
                            if img_hash not in used_set:
                                load_and_sanitize_image(io.BytesIO(raw_bytes))
                                print(f"[FX_TWITTER] ¡Imagen nueva extraída con éxito de @{username}!")
                                return raw_bytes, img_hash, {
                                    "source_type": "fxtwitter",
                                    "source_file": image_url,
                                    "source_author": username,
                                    "source_tweet_id": tweet_id,
                                    "fallback_activated": False,
                                }
                    except Exception as exc:
                        print(f"[FX_TWITTER] Error al descargar imagen {image_url}: {exc}")

    # 2. INTENTO CON TWSCRAPE (Si FxTwitter falló y hay un pool disponible)
    if not force_fallback and pool and active_usernames:
        print("[IMAGE_SOURCE] FxTwitter no dio resultados. Intentando con twscrape (X)...")
        shuffled_users = list(active_usernames)
        random.shuffle(shuffled_users)

        for username in shuffled_users:
            try:
                candidates = await get_user_timeline_image_candidates(pool, username, limit=5)
                for candidate in candidates:
                    raw_bytes = await download_image_bytes(candidate["image_url"])
                    img_hash = compute_image_hash(raw_bytes)

                    if img_hash not in used_set:
                        load_and_sanitize_image(io.BytesIO(raw_bytes))
                        return raw_bytes, img_hash, {
                            "source_type": "x_twitter",
                            "source_file": candidate["image_url"],
                            "source_author": candidate["author_username"],
                            "source_tweet_url": candidate["tweet_url"],
                            "source_tweet_id": candidate["tweet_id"],
                            "fallback_activated": False,
                        }
            except Exception as exc:
                print(f"[IMAGE_SOURCE] Excepción al consultar @{username} en X (twscrape): {exc}. Continuando...")

    # 3. FALLBACK LOCAL
    reason = "Forzado por prueba" if force_fallback else "FxTwitter y twscrape fallaron o no dieron imágenes nuevas"
    print(f"[IMAGE_SOURCE] Activando catálogo local de reserva. Motivo: {reason}")

    raw_bytes, img_hash, metadata = select_local_image_fallback(local_images_dir, used_hashes)
    metadata["fallback_activated"] = True
    metadata["fallback_reason"] = reason

    return raw_bytes, img_hash, metadata

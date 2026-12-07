"""Orquestador principal de ejecución del bot (simulación y publicación)."""

import argparse
import asyncio
from datetime import datetime, timezone
import io
import os
import sys
from pathlib import Path
from typing import List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.state_manager import load_state, save_state, record_entry
from src.text_processor import (
    extract_phrases_from_pdf,
    compute_hash,
    get_available_phrase,
)
from src.markov_generator import generate_markov_sentence
from src.decision_engine import decide_creative_parameters
from src.image_composer import (
    load_and_sanitize_image,
    render_meme,
    export_to_bluesky_jpeg,
    compute_image_hash,
    analyze_image_metrics,
)
from src.publisher import publish_meme_to_bluesky
from src.x_config import get_active_usernames
from src.x_scraper import initialize_x_pool, verify_x_account_status
from src.image_source import acquire_image_with_fallback


def split_phrase_into_meme_layout(phrase: str) -> Tuple[str, str]:
    """Divide una frase en texto superior e inferior de forma equilibrada."""
    words = phrase.split()
    total_words = len(words)

    if total_words <= 5:
        return "", phrase.strip()

    midpoint = total_words // 2
    top_part = " ".join(words[:midpoint]).strip()
    bottom_part = " ".join(words[midpoint:]).strip()
    return top_part, bottom_part


def build_markdown_summary(
    dry_run: bool,
    phrase: str,
    phrase_hash: str,
    top_text: str,
    bottom_text: str,
    generation_method: str,
    decision_plan: dict,
    image_metadata: dict,
    image_hash: str,
    dimensions: Tuple[int, int],
    file_size_kb: float,
    metrics: dict,
    post_info: dict | None = None,
) -> str:
    """Construye el reporte estructurado en formato Markdown para GitHub Step Summary."""
    if dry_run:
        status_line = "🟡 **MODO SIMULACIÓN (DRY RUN - SIN PUBLICAR)**"
        post_section = "- **Publicación en Bluesky:** Omitida deliberadamente por modo simulación."
    else:
        status_line = "🟢 **PUBLICACIÓN CONFIRMADA EN BLUESKY**"
        post_section = f"""- **URL Pública:** [{post_info['post_url']}]({post_info['post_url']})
- **URI AT-Protocol:** `{post_info['uri']}`
- **CID del post:** `{post_info['cid']}`"""

    if image_metadata.get("source_type") == "x_twitter":
        source_desc = f"""- **Fuente:** X/Twitter (Cuenta autorizada)
- **Autor de origen:** `@{image_metadata.get('source_author')}`
- **Tweet de origen:** [{image_metadata.get('source_tweet_url')}]({image_metadata.get('source_tweet_url')})
- **Fallback activado:** `No`"""
    else:
        source_desc = f"""- **Fuente:** Catálogo Local de Reserva
- **Archivo:** `{image_metadata.get('source_file')}`
- **Fallback activado:** `Sí`
- **Motivo:** `{image_metadata.get('fallback_reason', 'N/A')}`"""

    return f"""## Reporte de Ejecución: meme-bot

**Estado:** {status_line}

### 1. Estrategia y Aprendizaje Creativo
- **Etapa activa:** `{decision_plan.get('phase_name')}`
- **Modo de decisión:** `{'🎲 Exploración (Variabilidad)' if decision_plan.get('decision_mode') == 'exploration' else '🎯 Explotación (Preferencia por Score)'}`
- **Técnica textual ejecutada:** `{generation_method}`

### 2. Procedencia de la Imagen
{source_desc}
- **Dimensiones finales:** `{dimensions[0]} x {dimensions[1]} px` (Proporción: `{metrics['aspect_ratio']}`)
- **Luminosidad perceptual:** `{metrics['approx_luminosity']} / 255`
- **Peso JPEG:** `{file_size_kb:.2f} KB`
- **Hash SHA-256 de imagen:** `{image_hash[:16]}...`

### 3. Contenido Textual (Cadáver Exquisito)
- **Frase:**
  > "{phrase}"
- **Hash SHA-256 de frase:** `{phrase_hash[:16]}...`
- **Distribución visual:**
  - **Texto superior (Top):** `{top_text if top_text else "(Vacío)"}`
  - **Texto inferior (Bottom):** `{bottom_text if bottom_text else "(Vacío)"}`

### 4. Registro y Persistencia
{post_section}
- **Persistencia en state.json:** {"Omitida (Dry Run)" if dry_run else "Registrada atómicamente"}
"""


async def main_async() -> None:
    parser = argparse.ArgumentParser(description="Orquestador de meme-bot.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Ejecuta el pipeline sin publicar y sin alterar state.json.",
    )
    # NUEVO: Bandera para forzar el scraping y fallar si X no responde
    parser.add_argument(
        "--strict-x",
        action="store_true",
        help="Fuerza el scraping en X. Si falla, aborta el bot en lugar de usar el catálogo local.",
    )
    args = parser.parse_args()

    print(f"[BOT] Iniciando ciclo de ejecución. Modo Dry Run: {args.dry_run} | Strict X: {args.strict_x}")

    state_file = ROOT_DIR / "data" / "state.json"
    pdf_file = ROOT_DIR / "data" / "corpus.pdf"
    local_images_dir = ROOT_DIR / "data" / "images"
    allowlist_file = ROOT_DIR / "data" / "x_allowlist.json"
    output_image_path = ROOT_DIR / "output_meme.jpg"
    summary_path = ROOT_DIR / "summary.md"

    # 1. Cargar estado
    state = load_state(state_file)
    used_phrases = state.get("used_phrase_hashes", [])
    used_images = state.get("used_image_hashes", [])
    print(f"[ESTADO] Frases usadas: {len(used_phrases)} | Imágenes usadas: {len(used_images)}")

    # 2. Consultar motor de decisiones creativas
    decision_plan = decide_creative_parameters(state)
    print(f"[APRENDIZAJE] Etapa: {decision_plan['phase_name']} | Modo: {decision_plan['decision_mode']}")

    # 3. Selección y síntesis de frase
    corpus_sentences = extract_phrases_from_pdf(pdf_file)
    selected_phrase = None
    generation_method = "verbatim_extract"

    if decision_plan["use_markov"]:
        print("[TEXTO] Motor de decisión seleccionó: Cadenas de Markov.")
        markov_candidate = generate_markov_sentence(
            sentences=corpus_sentences,
            used_hashes=used_phrases,
            compute_hash_fn=compute_hash,
            min_words=5,
            max_words=15,
        )
        if markov_candidate:
            selected_phrase = markov_candidate
            generation_method = "markov_chain"

    if not selected_phrase:
        print("[TEXTO] Empleando extracción literal del corpus PDF.")
        selected_phrase = get_available_phrase(corpus_sentences, used_phrases)
        generation_method = "verbatim_extract"

    if not selected_phrase:
        print("ERROR CRÍTICO: No hay frases disponibles en el corpus.")
        sys.exit(1)

    phrase_hash = compute_hash(selected_phrase)
    print(f"[TEXTO] Frase ({generation_method}): \"{selected_phrase}\" (Hash: {phrase_hash[:12]}...)")

    # 4. Inicializar pool de X si existen credenciales
    x_user = os.getenv("X_USERNAME")
    x_token = os.getenv("X_AUTH_TOKEN")
    x_ct0 = os.getenv("X_CT0")

    pool = None
    if x_user and x_token and x_ct0:
        db_path = ROOT_DIR / "accounts.db"
        try:
            print(f"[X_SCRAPER] Inicializando pool de X para @{x_user}...")
            pool = await initialize_x_pool(db_path, x_user, x_token, x_ct0)
            is_active = await verify_x_account_status(pool, x_user)
            if not is_active:
                print("[X_SCRAPER] Advertencia: La cuenta de X parece inactiva o las cookies expiraron.")
                pool = None
            else:
                print("[X_SCRAPER] Cuenta de X verificada y lista para scrapear.")
        except Exception as exc:
            # FIX: Ahora imprimimos el error real en lugar de tragárnoslo
            print(f"[X_SCRAPER] Error al inicializar twscrape: {exc}")
            pool = None
    else:
        print("[X_SCRAPER] Faltan credenciales en las variables de entorno (X_USERNAME, X_AUTH_TOKEN, X_CT0).")

    # FIX: Si pedimos strict-x y el pool falló, abortamos la ejecución
    if args.strict_x and not pool:
        print("ERROR CRÍTICO: Se solicitó --strict-x, pero no se pudo inicializar el pool de X/Twitter.")
        print("Abortando ejecución para evitar caer en el catálogo local.")
        sys.exit(1)

    active_users = get_active_usernames(allowlist_file) if allowlist_file.exists() else []

    # 5. Adquirir imagen (X con fallback local)
    raw_img_bytes, img_hash, img_metadata = await acquire_image_with_fallback(
        pool=pool,
        active_usernames=active_users,
        used_hashes=used_images,
        local_images_dir=local_images_dir,
    )
    
    print(f"[IMAGEN] Fuente seleccionada: {img_metadata['source_type']} (Hash: {img_hash[:12]}...)")
    
    # FIX: Si obtuvimos fallback local pero queríamos estrictamente X, abortamos
    if args.strict_x and img_metadata.get("fallback_activated"):
        print(f"ERROR CRÍTICO: Se solicitó --strict-x, pero se activó el fallback local.")
        print(f"Motivo del fallo: {img_metadata.get('fallback_reason')}")
        sys.exit(1)

    # 6. Renderizado con Pillow
    sanitized_image = load_and_sanitize_image(io.BytesIO(raw_img_bytes))
    top_text, bottom_text = split_phrase_into_meme_layout(selected_phrase)

    meme_canvas = render_meme(
        sanitized_image,
        top_text=top_text,
        bottom_text=bottom_text,
    )

    jpeg_bytes = export_to_bluesky_jpeg(meme_canvas)
    file_size_kb = len(jpeg_bytes) / 1024
    output_image_path.write_bytes(jpeg_bytes)

    metrics = analyze_image_metrics(sanitized_image)
    w, h = meme_canvas.size

    post_info = None

    # 7. Publicación si no es dry-run
    if not args.dry_run:
        print("[PUBLICACIÓN] Publicando en Bluesky...")
        post_caption = f"{selected_phrase}\n\n#cadáverexquisito #bot"
        alt_description = f"Meme de cadáver exquisito digital: '{selected_phrase}'"

        try:
            post_info = publish_meme_to_bluesky(
                image_bytes=jpeg_bytes,
                post_text=post_caption,
                alt_text=alt_description,
                width=w,
                height=h,
            )
            print(f"[PUBLICACIÓN] Éxito: {post_info['post_url']}")
        except Exception as exc:
            print(f"ERROR CRÍTICO AL PUBLICAR: {exc}")
            sys.exit(1)

        # 8. Persistir en el estado con modo de aprendizaje
        text_pos = "top_and_bottom" if (top_text and bottom_text) else ("top_only" if top_text else "bottom_only")
        lines_count = (1 if top_text else 0) + (1 if bottom_text else 0)
        now_iso = datetime.now(timezone.utc).isoformat()

        entry_metadata = {
            "uri": post_info["uri"],
            "cid": post_info["cid"],
            "post_url": post_info["post_url"],
            "published_at": now_iso,
            "source_type": img_metadata.get("source_type", "desconocido"),
            "source_file": img_metadata.get("source_file", ""),
            "source_author": img_metadata.get("source_author", ""),
            "source_tweet_url": img_metadata.get("source_tweet_url", ""),
            "source_tweet_id": img_metadata.get("source_tweet_id", ""),
            "fallback_activated": img_metadata.get("fallback_activated", False),
            "decision_mode": decision_plan["decision_mode"],
            "learning_phase": decision_plan["phase_name"],
            "generation_method": generation_method,
            "is_markov": (generation_method == "markov_chain"),
            "phrase_text": selected_phrase,
            "lines_count": lines_count,
            "text_position": text_pos,
            "aspect_ratio": metrics["aspect_ratio"],
            "approx_luminosity": metrics["approx_luminosity"],
            "likes": 0,
            "reposts": 0,
            "replies": 0,
            "quotes": 0,
            "score": 0.0,
        }

        record_entry(state, phrase_hash, img_hash, entry_metadata)
        save_state(state_file, state)
        print(f"[ESTADO] Estado actualizado y guardado en {state_file.name}.")
    else:
        print("[DRY RUN] Simulación completada con éxito. No se registraron cambios en state.json.")

    # 9. Reporte Markdown
    summary_content = build_markdown_summary(
        dry_run=args.dry_run,
        phrase=selected_phrase,
        phrase_hash=phrase_hash,
        top_text=top_text,
        bottom_text=bottom_text,
        generation_method=generation_method,
        decision_plan=decision_plan,
        image_metadata=img_metadata,
        image_hash=img_hash,
        dimensions=(w, h),
        file_size_kb=file_size_kb,
        metrics=metrics,
        post_info=post_info,
    )
    summary_path.write_text(summary_content, encoding="utf-8")


def main() -> None:
    asyncio.run(main_async())


if __name__ == "__main__":
    main()

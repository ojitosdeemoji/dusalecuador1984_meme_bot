# 🎭 dusalecuador1984_meme_bot: Autonomous Cybernetic Collage & Satire Engine
### *Generador autónomo de collage y sátira algorítmica (Bilingual Technical & Conceptual Report)*

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![Protocol: AT / Bluesky](https://img.shields.io/badge/Protocol-AT%20%2F%20Bluesky-0085ff.svg)](https://bsky.app/profile/dusalecuador.bsky.social)

---

## 🇬🇧 English Technical & Conceptual Overview

### Abstract
**`dusalecuador1984_meme_bot`** is an open-source, autonomous cybernetic agent and computational media-art project designed to synthesize, compose, and publish algorithmic political satire on decentralized social networks (Bluesky / AT Protocol). The system juxtaposes probabilistic text fragments synthesized via **Markov Chains** from George Orwell’s *1984* with public institutional imagery retrieved dynamically from official government communication channels. Operating continuously via serverless GitHub Actions with an adaptive reinforcement feedback loop, the project investigates distributed authorship, algorithmic discourse analysis, and memetic culture as critical commentary in the digital public sphere.

### 1. Conceptual Framework & Media Theory
In contemporary hyper-mediated environments, digital satire and memetic expression frequently face institutional scrutiny and algorithmic moderation. **`dusalecuador1984_meme_bot`** addresses this tension through three research axes:

1. **Distributed & Cybernetic Authorship:** Rather than operating as a manual publishing tool, the software functions as an autonomous cybernetic loop. The artist acts as a systems architect and conceptual director, delegating real-time synthesis and publication to deterministic and probabilistic algorithms.
2. **Discourse Juxtaposition & Semiotic Detournement:** By pairing official state communication photography with dystopian literary syntax (*1984*), the system creates an automated *détournement*—exposing the aesthetic and rhetorical structures of institutional power.
3. **Audience-in-the-Loop Cybernetics:** Through automated telemetry (`metrics_collector` and `decision_engine`), public engagement (likes and reposts) feeds back into the scoring weights, allowing the audience to co-evolve the bot's generative parameters over time.

### 2. System Architecture & Pipeline
The repository treats GitHub not merely as static version control, but as a self-sustaining runtime environment using scheduled workflows (`publish.yml`) and atomic JSON state persistence (`data/state.json`):

```text
       ┌────────────────────────┐         ┌────────────────────────┐
       │   data/corpus.pdf      │         │  Public Institutional  │
       │    (1984 Text Corpus)  │         │   Image Sources (Web)  │
       └───────────┬────────────┘         └───────────┬────────────┘
                   │                                  │
                   ▼                                  ▼
       ┌────────────────────────┐         ┌────────────────────────┐
       │  src/markov_generator  │         │    src/image_source    │
       │   (Markov Synthesis)   │         │ (Retrieval + Fallback) │
       └───────────┬────────────┘         └───────────┬────────────┘
                   │                                  │
                   └────────────────┬─────────────────┘
                                    │
                                    ▼
                      ┌───────────────────────────┐
                      │    src/image_composer     │
                      │  (Pillow Layer Rendering) │
                      └─────────────┬─────────────┘
                                    │
                                    ▼
                      ┌───────────────────────────┐
                      │       src/publisher       │
                      │  (AT Protocol / Bluesky)  │
                      └─────────────┬─────────────┘
                                    │
                                    ▼
       ┌────────────────────────┐       ┌────────────────────────┐
       │  src/metrics_collector │       │    data/state.json     │
       │  (Telemetry Feedback)  │──────▶│  (Atomic Persistence)  │
       └───────────┬────────────┘       └───────────┬────────────┘
                   │                                │
                   ▼                                ▼
       ┌────────────────────────┐       ┌────────────────────────┐
       │      src/scoring       │──────▶│  src/decision_engine   │
       │   (Temporal Decay)     │       │ (Exploration/Exploit.) │
       └────────────────────────┘       └────────────────────────┘
```

### 3. Technical Modules (`src/`)

* **`src/markov_generator.py`**: Parses and tokenizes the literary corpus (`corpus.pdf`) to generate probabilistic aphorisms and authoritarian-style syntactic structures without heavy LLM overhead.
* **`src/image_source.py`**: Retrieves current public photographic assets from institutional feeds with resilient fallback mechanisms.
* **`src/image_composer.py`**: Uses `Pillow` (PIL) to dynamically calculate bounding boxes, typography scaling, and visual overlays, rendering standardized memetic compositions.
* **`src/publisher.py`**: Authenticates and dispatches rich media posts (images + alt-text/captions) to Bluesky via the **AT Protocol**.
* **`src/metrics_collector.py`, `src/scoring.py` & `src/decision_engine.py`**: Implements a lightweight multi-armed bandit / exploration-exploitation loop with temporal decay, reading social telemetry to balance novel generative strategies against historically engaging patterns.

### 4. Reproducibility & Open-Source Roadmap

This repository is licensed under the **MIT License** to serve as an accessible educational template for digital artists, creative coders, and researchers exploring low-cost autonomous bots, AT Protocol integration, and physical-computing extensions (bridging bot telemetry with embedded microcontrollers and thermal receipt printers).

* See `docs/operations_manual.md` for deployment and environment variable configuration.
* Run `pytest tests/test_health_check.py` to verify pipeline integrity.

---

## 🇪🇸 Informe Conceptual y Técnico en Español

### Resumen
**`dusalecuador1984_meme_bot`** es un agente cibernético autónomo de código abierto diseñado para generar, componer y publicar sátira política algorítmica. La obra fusiona fragmentos del texto clásico *1984* de George Orwell (sintetizados mediante **Cadenas de Markov**) con imágenes institucionales públicas extraídas de canales oficiales. Todo el ciclo de vida —desde la síntesis textual hasta la retroalimentación de métricas— se ejecuta de forma desatendida mediante GitHub Actions sobre el protocolo descentralizado **AT Protocol (Bluesky)**, operando como una investigación práctica sobre autoría distribuida, cultura memética y libertad de expresión en la esfera digital.

### 👁️ Declaración Conceptual
En el contexto hipervigilado del presente sociopolítico, las tensiones entre la sátira digital y el control institucional sobre la expresión en redes sociales han reavivado debates propios de la distopía orwelliana. **`dusalecuador1984_meme_bot`** responde a este escenario mediante tres ejes:

1. **Autoría Cibernética y Distribuida:** El artista actúa como arquitecto de sistemas y director conceptual, desplazando la ejecución cotidiana hacia un bucle algorítmico transparente y auditable.
2. **Desvío Semiótico (*Détournement*) Automatizado:** Al cruzar la imaginería oficial del poder institucional con la sintaxis del control político distópico de *1984*, el sistema genera un distanciamiento crítico automatizado.
3. **Cibernética de Retroalimentación Social:** El público no es un receptor pasivo; sus interacciones (likes y reposts) son leídas por el motor de decisión para recalibrar probabilísticamente las futuras composiciones del bot.

### 🛠️ Componentes Técnicos

* **Síntesis de Markov (`src/markov_generator`):** Descompone la novela *1984* para generar aforismos y estructuras sintácticas de tono autoritario de forma probabilística y con mínimo consumo computacional.
* **Extracción de Imagen (`src/image_source`):** Recupera material fotográfico público de contingencia institucional con mecanismos de respaldo (*fallback*).
* **Composición Visual (`src/image_composer`):** Renderizado dinámico de tipografía y capas mediante `Pillow`, estructurando el formato visual del meme como vehículo de crítica cultural.
* **Motor de Decisión Adaptativo (`src/metrics_collector`, `src/scoring`, `src/decision_engine`):** Monitorea la respuesta de la audiencia en Bluesky aplicando atenuación temporal (*temporal decay*) y balance de exploración/explotación para ajustar gradualmente las estrategias generativas de la obra.

---

* **Live Agent / Agente en vivo:** [@dusalecuador.bsky.social](https://bsky.app/profile/dusalecuador.bsky.social)
* **Author / Autor:** [ojitosdeemoji](https://ojitosdeemoji.nekoweb.org/)

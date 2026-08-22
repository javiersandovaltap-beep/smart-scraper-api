# Smart Scraper API

![Python](https://img.shields.io/badge/python-3.14-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.141-009688)
![Docker](https://img.shields.io/badge/docker-ready-2496ED)
![License](https://img.shields.io/github/license/javiersandovaltap-beep/smart-scraper-api)

> API REST que expone datos extraídos vía scraping en tiempo real. Los clientes consumen endpoints JSON sin conocer cómo funciona el scraping internamente.


## Características

- **Scraping en tiempo real** de sitios dinámicos (Playwright) y estáticos (BeautifulSoup4)
- **Cache con TTL** en memoria, con endpoint dedicado para limpiarla manualmente (`POST /cache/clear`)
- **Rate limiting** por IP (100 req/min en endpoints de scraping) para proteger el servicio de abuso
- **Logging estructurado en JSON** por request (`structlog`), listo para pipelines de observabilidad
- **Dockerizado**: `docker compose up` levanta la API con todas sus dependencias, incluyendo el runtime de Chromium
- **Testeado**: suite de pytest con casos de éxito, error de red y error de parseo, sin llamadas reales a internet

## Casos de uso

- Monitoreo de precios de productos (retail, e-commerce)
- Consolidación de datos desde múltiples fuentes web
- Feed de noticias o contenido personalizado

## Stack técnico

| Componente | Uso |
|---|---|
| `FastAPI` | API REST de alto rendimiento con documentación automática |
| `Playwright` | Scraping de sitios dinámicos con JavaScript |
| `BeautifulSoup4` | Parsing de HTML estático |
| `pydantic` | Validación de datos y esquemas |
| `uvicorn` | Servidor ASGI |
| `structlog` | Logging estructurado en JSON por request |
| `slowapi` | Rate limiting por IP |
| `TTLCache` en memoria | Caché simple con expiración por proceso |
| `pytest` | Suite de tests unitarios |
| `Docker` | Empaquetado y ejecución reproducible |

## Inicio rápido

### Con Docker (recomendado)

```bash
git clone https://github.com/javiersandovaltap-beep/smart-scraper-api
cd smart-scraper-api
docker compose up
```

La API queda disponible en `http://localhost:8000`.

### Manual

```bash
git clone https://github.com/javiersandovaltap-beep/smart-scraper-api
cd smart-scraper-api
pip install -r requirements.txt
playwright install chromium
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Nota: `uvicorn` no está en PATH en algunos entornos. Si el comando `uvicorn` directo falla, usar `python -m uvicorn main:app` como se muestra arriba.

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET    | `/` | Información de la API |
| GET    | `/health` | Estado del servicio |
| GET    | `/scrape/quotes?pages=N` | Citas de ejemplo de quotes.toscrape.com (1 ≤ N ≤ 5) |
| GET    | `/scrape/prices?url=...` | Extracción de título y precio desde cualquier URL |
| POST   | `/cache/clear` | Limpia la caché en memoria manualmente |

Los endpoints `/scrape/*` están limitados a 100 solicitudes por minuto por IP; al superarse el límite responden `429`.

## Documentación interactiva

Una vez en ejecución, visita: `http://localhost:8000/docs`

## Testing

```bash
pytest
```

Los tests de los scrapers usan fixtures de HTML mockeadas y no hacen llamadas de red reales.

## Estructura del proyecto

```
smart_scraper_api/
├── main.py              # App FastAPI y endpoints
├── scrapers/
│   ├── __init__.py
│   ├── base_scraper.py  # Clase base con Playwright
│   ├── quotes_scraper.py
│   └── price_scraper.py
├── tests/                # Suite de pytest
├── models.py             # Esquemas Pydantic
├── cache.py              # Caché en memoria con TTL
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── AGENTS.md              # Reglas operativas para agentes IA
├── CLAUDE.md               # Reglas de trabajo para Claude Code
├── SESSION_STATE.md        # Estado actual del proyecto
├── ROADMAP.md               # Roadmap de mejoras (v2)
└── README.md
```

## Notas operativas

- La caché es en memoria por proceso; reiniciar el servidor la limpia (o usar `POST /cache/clear`).
- El endpoint `/scrape/prices` devuelve `null` para `price` y `currency` cuando la página objetivo no expone selectores de precio que el scraper reconozca.
- El User-Agent se configuró con un string completo de Chrome en `scrapers/base_scraper.py` para reducir rechazos de sitios anti-bot.
- TTL de caché para `/scrape/quotes`: 600 segundos (10 minutos).
- TTL de caché para `/scrape/prices`: 300 segundos (5 minutos).
- El rate limiting usa almacenamiento en memoria (no persiste entre reinicios ni se comparte entre réplicas).

## Estado del proyecto

Ver `SESSION_STATE.md` para el estado detallado: bugs conocidos, decisiones técnicas, lecciones aprendidas y progreso por fases. El roadmap de mejoras pendientes vive en `ROADMAP.md`.

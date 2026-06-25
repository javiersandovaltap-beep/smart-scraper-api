# Smart Scraper API

> API REST que expone datos extraídos vía scraping en tiempo real. Los clientes consumen endpoints JSON sin conocer cómo funciona el scraping internamente.

## Casos de uso

- Monitoreo de precios de productos (retail, e-commerce)
- Consolidación de datos desde múltiples fuentes web
- Feed de noticias o contenido personalizado

## Stack técnico

- `FastAPI` — API REST de alto rendimiento con documentación automática
- `Playwright` — scraping de sitios dinámicos con JavaScript
- `BeautifulSoup4` — parsing de HTML estático
- `pydantic` — validación de datos y esquemas
- `uvicorn` — servidor ASGI de producción
- `TTLCache` en memoria — caché simple con expiración por proceso

## Instalación

```bash
git clone https://github.com/javiersandovaltap-beep/smart-scraper-api
cd smart-scraper-api
pip install -r requirements.txt
playwright install chromium
```

## Ejecución

```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Nota: `uvicorn` no está en PATH en algunos entornos. Si el comando `uvicorn` directo falla, usar `python -m uvicorn main:app` como se muestra arriba.

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET    | `/` | Información de la API |
| GET    | `/scrape/quotes?pages=N` | Citas de ejemplo de quotes.toscrape.com (1 ≤ N ≤ 5) |
| GET    | `/scrape/prices?url=...` | Extracción de título y precio desde cualquier URL |
| GET    | `/health` | Estado del servicio |

## Documentación interactiva

Una vez en ejecución, visita: `http://localhost:8000/docs`

## Estructura del proyecto

```
smart_scraper_api/
├── main.py              # App FastAPI y endpoints
├── scrapers/
│   ├── __init__.py
│   ├── base_scraper.py  # Clase base con Playwright
│   ├── quotes_scraper.py
│   └── price_scraper.py
├── models.py            # Esquemas Pydantic
├── cache.py             # Caché en memoria con TTL
├── requirements.txt
├── AGENTS.md            # Reglas operativas para agentes IA
├── CLAUDE.md            # Reglas de trabajo para Claude Code
├── SESSION_STATE.md     # Estado actual del proyecto
└── README.md
```

## Notas operativas

- La caché es en memoria por proceso; reiniciar el servidor la limpia.
- El endpoint `/scrape/prices` devuelve `null` para `price` y `currency` cuando la página objetivo no expone selectores de precio que el scraper reconozca.
- El User-Agent se configuró con un string completo de Chrome 130 en `scrapers/base_scraper.py` para reducir rechazos de sitios anti-bot.
- TTL de caché para `/scrape/quotes`: 600 segundos (10 minutos).
- TTL de caché para `/scrape/prices`: 300 segundos (5 minutos).

## Estado del proyecto

Ver `SESSION_STATE.md` para el estado detallado: bugs conocidos, decisiones técnicas, lecciones aprendidas y progreso por fases.

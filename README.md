# Smart Scraper API

> API REST que expone datos extraÃ­dos vÃ­a scraping en tiempo real. Los clientes consumen endpoints JSON sin conocer cÃ³mo funciona el scraping internamente.

## Casos de uso

- Monitoreo de precios de productos (retail, e-commerce)
- ConsolidaciÃ³n de datos desde mÃºltiples fuentes web
- Feed de noticias o contenido personalizado

## Stack tÃ©cnico

- `FastAPI` â€” API REST de alto rendimiento con documentaciÃ³n automÃ¡tica
- `Playwright` â€” scraping de sitios dinÃ¡micos con JavaScript
- `BeautifulSoup4` â€” parsing de HTML estÃ¡tico
- `pydantic` â€” validaciÃ³n de datos y esquemas
- `uvicorn` â€” servidor ASGI de producciÃ³n
- `TTLCache` en memoria â€” cachÃ© simple con expiraciÃ³n por proceso

## InstalaciÃ³n

```bash
git clone https://github.com/javiersandovaltap-beep/smart-scraper-api
cd smart-scraper-api
pip install -r requirements.txt
playwright install chromium
```

## EjecuciÃ³n

```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Nota: `uvicorn` no estÃ¡ en PATH en algunos entornos. Si el comando `uvicorn` directo falla, usar `python -m uvicorn main:app` como se muestra arriba.

## Endpoints

| MÃ©todo | Ruta | DescripciÃ³n |
|--------|------|-------------|
| GET    | `/` | InformaciÃ³n de la API |
| GET    | `/scrape/quotes?pages=N` | Citas de ejemplo de quotes.toscrape.com (1 â‰¤ N â‰¤ 5) |
| GET    | `/scrape/prices?url=...` | ExtracciÃ³n de tÃ­tulo y precio desde cualquier URL |
| GET    | `/health` | Estado del servicio |

## DocumentaciÃ³n interactiva

Una vez en ejecuciÃ³n, visita: `http://localhost:8000/docs`

## Estructura del proyecto

```
smart_scraper_api/
â”œâ”€â”€ main.py              # App FastAPI y endpoints
â”œâ”€â”€ scrapers/
â”‚   â”œâ”€â”€ __init__.py
â”‚   â”œâ”€â”€ base_scraper.py  # Clase base con Playwright
â”‚   â”œâ”€â”€ quotes_scraper.py
â”‚   â””â”€â”€ price_scraper.py
â”œâ”€â”€ models.py            # Esquemas Pydantic
â”œâ”€â”€ cache.py             # CachÃ© en memoria con TTL
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ AGENTS.md            # Reglas operativas para agentes IA
â”œâ”€â”€ CLAUDE.md            # Reglas de trabajo para Claude Code
â”œâ”€â”€ SESSION_STATE.md     # Estado actual del proyecto
â””â”€â”€ README.md
```

## Notas operativas

- La cachÃ© es en memoria por proceso; reiniciar el servidor la limpia.
- El endpoint `/scrape/prices` devuelve `null` para `price` y `currency` cuando la pÃ¡gina objetivo no expone selectores de precio que el scraper reconozca.
- El User-Agent se configurÃ³ con un string completo de Chrome 130 en `scrapers/base_scraper.py` para reducir rechazos de sitios anti-bot.
- TTL de cachÃ© para `/scrape/quotes`: 600 segundos (10 minutos).
- TTL de cachÃ© para `/scrape/prices`: 300 segundos (5 minutos).

## Estado del proyecto

Ver `SESSION_STATE.md` para el estado detallado: bugs conocidos, decisiones tÃ©cnicas, lecciones aprendidas y progreso por fases.

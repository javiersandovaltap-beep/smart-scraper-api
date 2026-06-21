# 🔍 Smart Scraper API

> API REST que expone datos scrapeados en tiempo real. Clientes consumen endpoints JSON sin saber cómo funciona el scraping.

## 🎯 Casos de Uso Reales
- Monitor de precios de productos (retail, e-commerce)
- Extracción de ofertas laborales de portales de empleo
- Consolidación de datos de múltiples fuentes web
- Feed de noticias o contenido personalizado

## ⚙️ Stack
- `FastAPI` — API REST de alto rendimiento con documentación automática
- `Playwright` — scraping de sitios dinámicos con JavaScript
- `BeautifulSoup4` — parsing de HTML estático
- `pydantic` — validación de datos y schemas
- `uvicorn` — servidor ASGI de producción
- `apscheduler` — caché de resultados con actualización periódica

## 🚀 Instalación
```bash
git clone https://github.com/tu-usuario/smart-scraper-api
cd smart-scraper-api
pip install -r requirements.txt
playwright install chromium
python main.py
```

## 📡 Endpoints
| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/` | Info de la API |
| GET | `/scrape/quotes` | Citas de ejemplo (sitio demo) |
| GET | `/scrape/jobs?keyword={q}` | Ofertas laborales |
| GET | `/scrape/prices?url={url}` | Precios de producto |
| GET | `/health` | Estado del servicio |

## 📖 Documentación Interactiva
Una vez corriendo, visita: `http://localhost:8000/docs`

## 📂 Estructura
```
smart_scraper_api/
├── main.py              # FastAPI app y endpoints
├── scrapers/
│   ├── __init__.py
│   ├── base_scraper.py  # Clase base con Playwright
│   ├── quotes_scraper.py
│   ├── jobs_scraper.py
│   └── price_scraper.py
├── models.py            # Schemas Pydantic
├── cache.py             # Caché en memoria con TTL
├── config.py
└── requirements.txt
```

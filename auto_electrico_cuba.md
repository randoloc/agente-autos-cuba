# Agente: Auto Eléctrico Cuba

## Descripción
Agente autónomo que busca a diario anuncios de autos eléctricos (nuevos y usados) en Facebook, Revolico y la web general, normaliza los datos (precio, estado, kilometraje, SOH, maletero, autonomía WLTP/EPA) y envía un reporte HTML por correo electrónico.
Todo el stack es gratuito y no requiere APIs de pago.

## Herramientas (tools/)
El agente usará las siguientes funciones Python (archivo `tools/scraper_tools.py`):

- `buscar_en_google(query: str) -> list[dict]`
  Usa DuckDuckGo (gratuito) para buscar términos como "BYD Yuan Pro precio importar Cuba" y devuelve títulos, snippets y URLs.
- `extraer_pagina(url: str) -> str`
  Descarga el HTML de una página con `requests` y lo limpia con `BeautifulSoup`, extrayendo texto relevante.
- `scrape_revolico(paginas: int = 3) -> list[dict]`
  Navega las páginas de anuncios de autos en Revolico (sección de autos eléctricos) y extrae título, precio, descripción y URL de cada anuncio.
- `scrape_facebook_marketplace() -> list[dict]`
  Utiliza la librería gratuita `facebook-scraper` para obtener listados públicos de Facebook Marketplace con el término "auto eléctrico".
  *Nota: Facebook puede imponer límites; si falla, el agente lo reporta y continúa con las otras fuentes.*
- `enviar_reporte_html(asunto: str, cuerpo_html: str, destinatario: str)`
  Envía el reporte usando SMTP de Gmail (gratuito). Requiere credenciales en variables de entorno.

## Instrucciones diarias (tarea principal)

Cada día, cuando se active este agente (por ejemplo mediante cron o `opencode run`), deberá ejecutar el siguiente flujo:

1. **Búsqueda web general**
   - Llama a `buscar_en_google` con varias combinaciones de palabras clave:
     - "autos eléctricos nuevos importar Cuba precios 2025"
     - "BYD Yuan Pro precio Cuba"
     - "autos eléctricos usados Cuba Revolico"
     - "oferta coches eléctricos importación Cuba"
   - Para cada resultado, extrae la página con `extraer_pagina` si la URL parece contener una lista de vehículos o un anuncio con precio.

2. **Extracción de Revolico**
   - Ejecuta `scrape_revolico(paginas=5)` para obtener los anuncios más recientes de la categoría de autos eléctricos (si existe) o de una búsqueda con "eléctrico".

3. **Extracción de Facebook Marketplace**
   - Ejecuta `scrape_facebook_marketplace()`. Si la librería está caída o Facebook bloquea la solicitud, registra el error y continúa; el reporte lo mencionará en una sección "Fuentes no disponibles".

4. **Normalización de datos**
   Reúne todos los anuncios crudos (de Google, Revolico y Facebook) y normalízalos en una tabla con las siguientes columnas, completando con "N/D" si no se encuentra el dato:
   - **Precio** (en USD o CUP, convertido a USD usando tasa informal ~1 EUR = 1.05 USD si es necesario, o indicando moneda original)
   - **Estado** (Nuevo / Usado)
   - **Kilometraje** (en km; si viene en millas convierte: 1 mi = 1.609 km)
   - **SOH** (estado de salud de la batería, si aparece en la descripción)
   - **Capacidad del maletero** (litros)
   - **Autonomía real WLTP** (en km)
   - **Autonomía real EPA** (en km, si se menciona)
   - **Fuente** y **URL** del anuncio

   - Si un anuncio no tiene precio claro, usa el contexto de la página para inferirlo o descártalo.
   - Elimina duplicados exactos (misma URL o mismo título+precio+ubicación).

5. **Generación del reporte HTML**
   Construye una tabla HTML con estilo sencillo pero legible, que incluya:
   - Fecha del reporte
   - Número total de vehículos encontrados
   - Tabla ordenada por precio (de menor a mayor), con las columnas mencionadas
   - Sección "Fuentes no disponibles" si alguna herramienta falló
   - Nota al pie: "Reporte generado automáticamente por agente OpenCode"

6. **Envío por correo**
   - Envía el correo con `enviar_reporte_html` al destinatario configurado en la variable de entorno `REPORT_EMAIL`.
   - Asunto: "Reporte diario de autos eléctricos Cuba — [fecha]"

## Configuración necesaria

Antes de ejecutar el agente, asegúrate de tener instaladas las dependencias gratuitas:

```bash
pip install python-dotenv requests beautifulsoup4 duckduckgo-search facebook-scraper pandas
```
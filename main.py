import os
import re
from datetime import datetime
from dotenv import load_dotenv
from tools.scraper_tools import (
    buscar_en_google,
    extraer_pagina,
    scrape_revolico,
    scrape_facebook_marketplace,
    enviar_reporte_html
)

load_dotenv()


def normalizar_precio(precio_str: str) -> str:
    """Normaliza el precio a USD o indica la moneda original."""
    if not precio_str or precio_str == "N/D":
        return "N/D"
    return precio_str


def convertir_millas_a_km(millas: str) -> str:
    """Convierte millas a kilometros."""
    try:
        match = re.search(r"(\d+)", millas)
        if match:
            km = int(match.group(1)) * 1.609
            return f"{int(km)} km"
    except:
        pass
    return millas


def normalizar_anuncio(anuncio: dict, fuente: str) -> dict:
    """Normaliza un anuncio a formato estandar."""
    return {
        "precio": normalizar_precio(anuncio.get("precio", "N/D")),
        "estado": "N/D",
        "kilometraje": "N/D",
        "soh": "N/D",
        "maletero": "N/D",
        "autonomia_wltp": "N/D",
        "autonomia_epa": "N/D",
        "titulo": anuncio.get("titulo", "N/D")[:100],
        "descripcion": anuncio.get("descripcion", "")[:300],
        "fuente": fuente,
        "url": anuncio.get("url", "")
    }


def eliminar_duplicados(anuncios: list) -> list:
    """Elimina duplicados exactos por URL o titulo+precio."""
    seen = set()
    unique = []
    for a in anuncios:
        key = a.get("url") or f"{a.get('titulo')}_{a.get('precio')}"
        if key not in seen:
            seen.add(key)
            unique.append(a)
    return unique


def generar_html(anuncios: list, errores: list) -> str:
    """Genera el HTML del reporte."""
    fecha = datetime.now().strftime("%Y-%m-%d")
    
    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Reporte Autos Electricos Cuba</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #2c3e50; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
        th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
        th {{ background-color: #3498db; color: white; }}
        tr:nth-child(even) {{ background-color: #f9f9f9; }}
        .footer {{ margin-top: 20px; color: #7f8c8d; font-size: 12px; }}
        .error {{ background-color: #ffe6e6; padding: 10px; margin: 10px 0; }}
    </style>
</head>
<body>
    <h1>Reporte Diario de Autos Electricos Cuba</h1>
    <p><strong>Fecha:</strong> {fecha}</p>
    <p><strong>Total de vehiculos encontrados:</strong> {len(anuncios)}</p>
"""
    
    if errores:
        html += "<h2>Fuentes no disponibles</h2>"
        for error in errores:
            html += f'<div class="error">{error}</div>'
    
    if anuncios:
        html += """
    <table>
        <tr>
            <th>Precio</th>
            <th>Titulo</th>
            <th>Estado</th>
            <th>Kilometraje</th>
            <th>SOH</th>
            <th>Fuente</th>
            <th>URL</th>
        </tr>
"""
        for a in anuncios:
            html += f"""        <tr>
            <td>{a['precio']}</td>
            <td>{a['titulo']}</td>
            <td>{a['estado']}</td>
            <td>{a['kilometraje']}</td>
            <td>{a['soh']}</td>
            <td>{a['fuente']}</td>
            <td><a href="{a['url']}">Ver</a></td>
        </tr>
"""
        html += "    </table>"
    else:
        "<p>No se encontraron anuncios.</p>"
    
    html += """
    <div class="footer">
        <p>Reporte generado automaticamente por agente OpenCode</p>
    </div>
</body>
</html>"""
    
    return html


def main():
    """Orquesta el flujo principal del agente."""
    errores = []
    todos_anuncios = []
    
    print("=== Busqueda web general ===")
    queries = [
        "autos electricos nuevos importar Cuba precios 2025",
        "BYD Yuan Pro precio Cuba",
        "autos electricos usados Cuba Revolico",
        "oferta coches electricos importacion Cuba"
    ]
    
    for query in queries:
        print(f"Buscando: {query}")
        resultados = buscar_en_google(query)
        for r in resultados:
            contenido = extraer_pagina(r.get("url", ""))
            todos_anuncios.append({
                "titulo": r.get("title", ""),
                "precio": "N/D",
                "descripcion": contenido[:300],
                "url": r.get("url", ""),
                "fuente": "Google"
            })
    
    print("\n=== Extraccion de Revolico ===")
    try:
        revolico_results = scrape_revolico(paginas=5)
        todos_anuncios.extend(revolico_results)
    except Exception as e:
        errores.append(f"Revolico no disponible: {str(e)}")
    
    print("\n=== Extraccion de Facebook ===")
    try:
        fb_results = scrape_facebook_marketplace()
        todos_anuncios.extend(fb_results)
    except Exception as e:
        errores.append(f"Facebook no disponible: {str(e)}")
    
    print("\n=== Normalizacion de datos ===")
    normalizados = [normalizar_anuncio(a, a.get("fuente", "Web")) for a in todos_anuncios]
    unique_anuncios = eliminar_duplicados(normalizados)
    unique_anuncios.sort(key=lambda x: x["precio"])
    
    print(f"Total anuncios normalizados: {len(unique_anuncios)}")
    
    print("\n=== Generando reporte HTML ===")
    html = generar_html(unique_anuncios, errores)
    
    print("\n=== Enviando correo ===")
    destinatario = os.getenv("REPORT_EMAIL")
    if destinatario:
        asunto = f"Reporte diario de autos electricos Cuba - {datetime.now().strftime('%Y-%m-%d')}"
        enviar_reporte_html(asunto, html, destinatario)
    else:
        print("REPORT_EMAIL no configurado, guardando reporte localmente")
        with open("reporte.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("Reporte guardado en reporte.html")
    
    print("\n=== Proceso completado ===")


if __name__ == "__main__":
    main()
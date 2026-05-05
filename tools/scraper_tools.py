import requests
from bs4 import BeautifulSoup
import os
from typing import List, Dict
from duckduckgo_search import DDGS


def buscar_en_google(query: str) -> List[Dict]:
    """Busca en DuckDuckGo y devuelve resultados con titulos, snippets y URLs."""
    try:
        with DDGS() as ddgs:
            results = ddgs.text(query, max_results=10)
            return [
                {
                    "title": r.get("title", ""),
                    "snippet": r.get("body", ""),
                    "url": r.get("href", "")
                }
                for r in results
            ]
    except Exception as e:
        print(f"Error en buscar_en_google: {e}")
        return []


def extraer_pagina(url: str) -> str:
    """Descarga el HTML de una pagina y extrae texto relevante."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        for script in soup(["script", "style"]):
            script.decompose()
        
        texto = soup.get_text(separator=" ", strip=True)
        return texto[:5000]
    except Exception as e:
        print(f"Error al extraer {url}: {e}")
        return ""


def scrape_revolico(paginas: int = 3) -> List[Dict]:
    """Navega las paginas de anuncios de autos electricos en Revolico."""
    resultados = []
    base_url = "https://www.revolico.com/autos"
    
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        for page in range(1, paginas + 1):
            url = f"{base_url}?page={page}"
            response = requests.get(url, headers=headers, timeout=15)
            
            if response.status_code != 200:
                break
                
            soup = BeautifulSoup(response.text, "html.parser")
            
            for item in soup.select(".search-result-item, .listing-item"):
                titulo = item.select_one(".title, h3 a")
                precio = item.select_one(".price, .precio")
                desc = item.select_one(".description, .desc")
                link = item.select_one("a[href]")
                
                if link and link.get("href"):
                    resultados.append({
                        "titulo": titulo.get_text(strip=True) if titulo else "N/D",
                        "precio": precio.get_text(strip=True) if precio else "N/D",
                        "descripcion": desc.get_text(strip=True) if desc else "",
                        "url": link.get("href", ""),
                        "fuente": "Revolico"
                    })
                    
    except Exception as e:
        print(f"Error en scrape_revolico: {e}")
    
    return resultados


def scrape_facebook_marketplace() -> List[Dict]:
    """Obtiene listados de Facebook Marketplace usando facebook-scraper."""
    resultados = []
    
    try:
        from facebook_scraper import get_posts
        
        for post in get_posts("electric car", pages=3):
            resultados.append({
                "titulo": post.get("text", "")[:100],
                "precio": post.get("price", "N/D"),
                "descripcion": post.get("text", ""),
                "url": post.get("post_url", ""),
                "fuente": "Facebook"
            })
    except Exception as e:
        print(f"Error en scrape_facebook_marketplace: {e}")
        return []
    
    return resultados


def enviar_reporte_html(asunto: str, cuerpo_html: str, destinatario: str):
    """Envía el reporte por correo usando SMTP de Gmail."""
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    
    gmail_user = os.getenv("GMAIL_USER")
    gmail_app_password = os.getenv("GMAIL_APP_PASSWORD")
    
    if not gmail_user or not gmail_app_password:
        print("Credenciales de Gmail no configuradas")
        return
    
    msg = MIMEMultipart("alternative")
    msg["Subject"] = asunto
    msg["From"] = gmail_user
    msg["To"] = destinatario
    
    part = MIMEText(cuerpo_html, "html")
    msg.attach(part)
    
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(gmail_user, gmail_app_password)
            server.sendmail(gmail_user, destinatario, msg.as_string())
        print(f"Reporte enviado a {destinatario}")
    except Exception as e:
        print(f"Error al enviar correo: {e}")
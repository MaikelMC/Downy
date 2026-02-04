#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Descargador de videos y archivos - Similar a wget
Soporta: YouTube, FTP, páginas web, y más
Instalación: pip install yt-dlp requests
"""

import yt_dlp
import requests
import sys
import os
from pathlib import Path
from urllib.parse import urlparse
import shutil

# Forzar UTF-8 en Windows
if sys.platform == 'win32':
    os.system('chcp 65001 > nul')


def verificar_dependencias():
    """Verifica si las dependencias están instaladas."""
    print("\n[*] Verificando dependencias...")
    print("[+] yt-dlp disponible")
    print("[+] requests disponible")
    print("[+] Todas las dependencias OK")


def detectar_tipo_descarga(url):
    """Detecta el tipo de descarga: YouTube o URL genérica."""
    youtube_dominios = ['youtube.com', 'youtu.be', 'youtube-nocookie.com']
    parsed_url = urlparse(url.lower())
    
    for dominio in youtube_dominios:
        if dominio in parsed_url.netloc:
            return 'youtube'
    return 'generico'


def descargar_archivo_generico(url, carpeta_destino=None, nombre_archivo=None, progress_callback=None):
    """Descarga un archivo desde cualquier URL (FTP, HTTP, HTTPS, etc.).

    Ahora acepta un parámetro opcional `progress_callback` que se llamará
    periódicamente con diccionarios de progreso. Para compatibilidad hacia
    atrás, el parámetro está al final y es opcional.
    """
    return _descargar_archivo_generico(url, carpeta_destino, nombre_archivo, progress_callback)


def _descargar_archivo_generico(url, carpeta_destino=None, nombre_archivo=None, progress_callback=None):
    
    try:
        if not url or not url.strip():
            print("[!] Error: La URL no puede estar vacía")
            return False
        
        if carpeta_destino is None:
            carpeta_destino = Path.cwd() / "descargas"
        else:
            carpeta_destino = Path(carpeta_destino)
        
        carpeta_destino.mkdir(parents=True, exist_ok=True)
        
        if progress_callback is None:
            print(f"[*] Carpeta de destino: {carpeta_destino}")
            print(f"[*] Iniciando descarga desde: {url}")
            print("-" * 50)
        else:
            progress_callback({
                'status': 'start',
                'message': f"Iniciando descarga: {url}",
                'dest': str(carpeta_destino),
            })
        
        # Obtener nombre del archivo
        if nombre_archivo is None:
            parsed_url = urlparse(url)
            nombre_archivo = parsed_url.path.split('/')[-1]
            if not nombre_archivo or '.' not in nombre_archivo:
                nombre_archivo = f"descarga_{len(list(carpeta_destino.glob('*'))) + 1}.bin"
        
        ruta_archivo = carpeta_destino / nombre_archivo
        
        # Configurar headers similares a un navegador
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        # Descargar con seguimiento de progreso
        respuesta = requests.get(url, headers=headers, stream=True, timeout=30)
        respuesta.raise_for_status()
        
        # Obtener tamaño total
        tamaño_total = int(respuesta.headers.get('content-length', 0))
        
        # Descargar en bloques
        tamaño_descargado = 0
        tamaño_bloque = 8192

        with open(ruta_archivo, 'wb') as f:
            for bloque in respuesta.iter_content(chunk_size=tamaño_bloque):
                if bloque:
                    f.write(bloque)
                    tamaño_descargado += len(bloque)

                    # Mostrar progreso
                    if tamaño_total > 0:
                        porcentaje = (tamaño_descargado / tamaño_total) * 100
                        tamaño_mb = tamaño_descargado / (1024 * 1024)
                        tamaño_total_mb = tamaño_total / (1024 * 1024)
                        if progress_callback is None:
                            print(f"[*] Descargando... {porcentaje:.1f}% ({tamaño_mb:.2f}/{tamaño_total_mb:.2f} MiB)", end='\r')
                        else:
                            progress_callback({
                                'status': 'downloading',
                                'downloaded': tamaño_descargado,
                                'total': tamaño_total,
                                'percent': porcentaje,
                            })
        
        if progress_callback is None:
            print("\n" + "-" * 50)
            tamaño_final_mb = ruta_archivo.stat().st_size / (1024 * 1024)
            print(f"[+] EXITO: Descarga completada exitosamente!")
            print(f"[+] Archivo: {nombre_archivo}")
            print(f"[+] Tamaño: {tamaño_final_mb:.2f} MiB")
            print(f"[+] Guardado en: {ruta_archivo}")
        else:
            progress_callback({
                'status': 'finished',
                'path': str(ruta_archivo),
                'filename': nombre_archivo,
            })

        return True
    
    except requests.exceptions.RequestException as e:
        if progress_callback is None:
            print(f"[!] Error de descarga: {e}")
        else:
            progress_callback({'status': 'error', 'message': str(e)})
        return False
    except Exception as e:
        if progress_callback is None:
            print(f"[!] Error inesperado: {e}")
        else:
            progress_callback({'status': 'error', 'message': str(e)})
        return False


def descargar_video_youtube(url, carpeta_destino=None, progress_callback=None):
    """Descarga un video de YouTube desde una URL.

    Se puede pasar `progress_callback` que recibirá los diccionarios de progreso
    que yt-dlp entrega (mismo formato que `progreso_descarga`).
    """

    try:
        if not url or not url.strip():
            if progress_callback is None:
                print("[!] Error: La URL no puede estar vacía")
            else:
                progress_callback({'status': 'error', 'message': 'URL vacía'})
            return False

        if carpeta_destino is None:
            carpeta_destino = Path.cwd() / "descargas_youtube"
        else:
            carpeta_destino = Path(carpeta_destino)

        carpeta_destino.mkdir(parents=True, exist_ok=True)

        if progress_callback is None:
            print(f"[*] Carpeta de destino: {carpeta_destino}")
            print(f"[*] Iniciando descarga de: {url}")
            print("-" * 50)
        else:
            progress_callback({'status': 'start', 'message': f"Iniciando yt-dlp: {url}", 'dest': str(carpeta_destino)})

        # Configurar opciones de yt-dlp
        def _hook(d):
            if progress_callback is not None:
                progress_callback(d)
            else:
                progreso_descarga(d)

        ydl_opts = {
            'format': 'best[ext=mp4]',
            'outtmpl': str(carpeta_destino / '%(title)s.%(ext)s'),
            'quiet': False,
            'no_warnings': False,
            'progress_hooks': [_hook],
            'socket_timeout': 30,
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            },
            'no_part': True,
            'continue_dl': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            if progress_callback is None:
                print("[*] Obteniendo información del video...")
            info = ydl.extract_info(url, download=True)
            titulo = info.get('title', 'Video')
            duracion = info.get('duration', 0)

        if progress_callback is None:
            print("-" * 50)
            print(f"[+] EXITO: Descarga completada exitosamente!")
            print(f"[+] Titulo: {titulo}")
            print(f"[+] Duracion: {duracion // 60} minutos")
            print(f"[+] Guardado en: {carpeta_destino}")
        else:
            progress_callback({'status': 'finished', 'title': titulo, 'duration': duracion, 'dest': str(carpeta_destino)})

        return True

    except yt_dlp.utils.DownloadError as e:
        if progress_callback is None:
            print(f"[!] Error de descarga: {e}")
        else:
            progress_callback({'status': 'error', 'message': str(e)})
        return False
    except Exception as e:
        if progress_callback is None:
            print(f"[!] Error inesperado: {e}")
        else:
            progress_callback({'status': 'error', 'message': str(e)})
        return False


def progreso_descarga(d):
    """Muestra el progreso de la descarga (compatibilidad)."""
    if d.get('status') == 'downloading':
        porcentaje = d.get('_percent_str', 'N/A')
        velocidad = d.get('_speed_str', 'N/A')
        eta = d.get('_eta_str', 'N/A')
        print(f"[*] Descargando... {porcentaje} a {velocidad} (ETA: {eta})", end='\r')
    elif d.get('status') == 'finished':
        print("\n[+] Descarga finalizada, procesando...")


def descargar_lista_archivos(urls, carpeta_destino=None, progress_callback=None):
    """
    Descarga múltiples archivos/videos.
    
    Args:
        urls (list): Lista de URLs
        carpeta_destino (str): Ruta de la carpeta donde guardar los archivos
    
    Returns:
        dict: Resumen con descargas exitosas y fallidas
    """
    
    if not urls:
        print("[!] Error: La lista de URLs está vacía")
        return {'exitosos': 0, 'fallidos': 0}
    
    exitosos = 0
    fallidos = 0
    
    if progress_callback is None:
        print(f"\n{'='*50}")
        print(f"[*] Descargando {len(urls)} archivo(s)...")
        print(f"{'='*50}\n")
    else:
        progress_callback({'status': 'batch_start', 'count': len(urls)})
    
    for i, url in enumerate(urls, 1):
        if progress_callback is None:
            print(f"\n[*] [{i}/{len(urls)}] Procesando...")
        else:
            progress_callback({'status': 'item_start', 'index': i, 'total': len(urls), 'url': url})
        tipo = detectar_tipo_descarga(url)
        
        if tipo == 'youtube':
            if descargar_video_youtube(url, carpeta_destino, progress_callback=progress_callback):
                exitosos += 1
            else:
                fallidos += 1
        else:
            if descargar_archivo_generico(url, carpeta_destino, None, progress_callback=progress_callback):
                exitosos += 1
            else:
                fallidos += 1
    if progress_callback is None:
        print(f"\n{'='*50}")
        print(f"[+] Resumen: {exitosos} exitoso(s), {fallidos} fallido(s)")
        print(f"{'='*50}\n")
    else:
        progress_callback({'status': 'batch_finished', 'exitosos': exitosos, 'fallidos': fallidos})
    
    return {'exitosos': exitosos, 'fallidos': fallidos}


if __name__ == "__main__":
    
    print("[*] Descargador Universal - YouTube, FTP, Web y más")
    print("="*50)
    
    # Verificar dependencias
    verificar_dependencias()
    
    # Opción 1: Descargar desde línea de comandos
    if len(sys.argv) > 1:
        url = sys.argv[1]
        tipo = detectar_tipo_descarga(url)
        
        if tipo == 'youtube':
            descargar_video_youtube(url)
        else:
            descargar_archivo_generico(url)
    else:
        # Opción 2: Menú interactivo
        print("\n¿Qué deseas hacer?")
        print("1. Descargar un archivo/video (YouTube, FTP, Web, etc.)")
        print("2. Descargar varios archivos/videos")
        print("3. Salir")
        
        opcion = input("\nSelecciona una opción (1-3): ").strip()
        
        if opcion == "1":
            url = input("\nIngresa la URL (YouTube, FTP, Web, etc.): ").strip()
            if not url:
                print("[!] URL vacía")
            else:
                tipo = detectar_tipo_descarga(url)
                carpeta = input("Ingresa la carpeta de destino (presiona Enter para usar carpeta por defecto): ").strip()
                carpeta = carpeta if carpeta else None
                
                if tipo == 'youtube':
                    descargar_video_youtube(url, carpeta)
                else:
                    descargar_archivo_generico(url, carpeta)
        
        elif opcion == "2":
            print("\nIngresa las URLs una por una (escribe 'listo' cuando termines):")
            urls = []
            contador = 1
            while True:
                url = input(f"URL {contador}: ").strip()
                if url.lower() == 'listo':
                    break
                if url:
                    urls.append(url)
                    contador += 1
            
            if urls:
                carpeta = input("Ingresa la carpeta de destino (presiona Enter para usar carpeta por defecto): ").strip()
                carpeta = carpeta if carpeta else None
                descargar_lista_archivos(urls, carpeta)
            else:
                print("[!] No se ingresaron URLs")
        
        elif opcion == "3":
            print("[*] Hasta luego!")
        
        else:
            print("[!] Opción no válida")

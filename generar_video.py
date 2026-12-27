"""
Genera el video de presentación a partir de las fotos de la carpeta "fotos".

Uso: poné las fotos en la carpeta "fotos" (se ordenan por nombre: 01.jpg, 02.jpg...)
y ejecutá "Generar video.bat" (o: python generar_video.py).

Opciones: python generar_video.py --help (carpetas, segundos, vueltas, tamaño y FPS).

Resultado (carpeta "salida"):
  - presentacion.mp4  -> el video completo, con todas las vueltas.
  - vuelta_unica.mp4  -> una sola vuelta que empalma perfecto consigo misma,
                         por si el reproductor del evento tiene modo "repetir".
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

try:  # Soporte para fotos de iPhone (.heic)
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

# ----------------------------- CONFIGURACIÓN -----------------------------
ANCHO, ALTO = 1920, 1280      # Proporción 3:2 (por ejemplo, una pantalla de 3 x 2 m)
SEGUNDOS_POR_FOTO = 5         # Tiempo que se ve cada foto
DURACION_TRANSICION = 1.0     # Segundos que dura cada transición
VUELTAS = 4                   # 1 pasada + 3 repeticiones
ZOOM_MAXIMO = 0.06            # Zoom suave tipo "Ken Burns" (6 %). 0 = sin zoom
FPS = 30

# Transiciones elegantes; se van alternando para que no se repitan seguidas.
TRANSICIONES = [
    "fade", "smoothleft", "circleopen", "dissolve", "smoothup",
    "slideleft", "zoomin", "radial", "smoothright", "fadeblack",
    "wipeleft", "smoothdown",
]
# -------------------------------------------------------------------------

BASE = Path(__file__).resolve().parent
CARPETA_FOTOS = BASE / "fotos"
CARPETA_SALIDA = BASE / "salida"
EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".bmp"}


def buscar_ffmpeg() -> str:
    """Encuentra ffmpeg en el PATH o en la carpeta donde lo instala winget."""
    ruta = shutil.which("ffmpeg")
    if ruta:
        return ruta
    paquetes = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    for candidato in paquetes.glob("Gyan.FFmpeg*/**/bin/ffmpeg.exe"):
        return str(candidato)
    sys.exit("No encontré FFmpeg. Instalalo con: winget install Gyan.FFmpeg")


def ejecutar(ffmpeg: str, args: list[str]) -> None:
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", *args]
    resultado = subprocess.run(cmd)
    if resultado.returncode != 0:
        sys.exit("FFmpeg falló. Revisá los mensajes de arriba.")


def preparar_foto(origen: Path, destino: Path) -> None:
    """Arma un cuadro 3:2 al doble de resolución (para que el zoom sea fluido):
    la foto entera al centro y, de fondo, la misma foto ampliada y desenfocada."""
    w, h = ANCHO * 2, ALTO * 2
    foto = ImageOps.exif_transpose(Image.open(origen)).convert("RGB")

    # Fondo: la foto cubriendo todo el cuadro, desenfocada y un poco oscurecida
    fondo = ImageOps.fit(foto, (w, h), Image.LANCZOS)
    fondo = fondo.resize((w // 8, h // 8), Image.LANCZOS).filter(ImageFilter.GaussianBlur(6))
    fondo = fondo.resize((w, h), Image.LANCZOS)
    fondo = ImageEnhance.Brightness(fondo).enhance(0.55)

    # Frente: la foto completa, sin recortar, con una sombra suave
    frente = ImageOps.contain(foto, (w, h), Image.LANCZOS)
    x, y = (w - frente.width) // 2, (h - frente.height) // 2
    if frente.size != (w, h):
        sombra = Image.new("L", (w, h), 0)
        sombra.paste(150, (x, y, x + frente.width, y + frente.height))
        sombra = sombra.filter(ImageFilter.GaussianBlur(40))
        fondo.paste(Image.new("RGB", (w, h), (0, 0, 0)), (0, 0), sombra)
    fondo.paste(frente, (x, y))
    fondo.save(destino, quality=95)


def crear_clip(ffmpeg: str, imagen: Path, destino: Path, acercar: bool) -> None:
    """Convierte una imagen en un clip con zoom suave (alterna acercar/alejar)."""
    dur = SEGUNDOS_POR_FOTO + DURACION_TRANSICION
    if acercar:
        z = f"(1+{ZOOM_MAXIMO}*t/{dur})"
    else:
        z = f"(1+{ZOOM_MAXIMO}*(1-t/{dur}))"
    w2, h2 = ANCHO * 2, ALTO * 2
    filtro = (
        f"scale=w='trunc({w2}*{z}/2)*2':h='trunc({h2}*{z}/2)*2':eval=frame:flags=bicubic,"
        f"crop={w2}:{h2},scale={ANCHO}:{ALTO}:flags=lanczos,"
        f"fps={FPS},format=yuv420p,setsar=1"
    )
    ejecutar(ffmpeg, [
        "-loop", "1", "-framerate", str(FPS), "-t", str(dur), "-i", str(imagen),
        "-vf", filtro, "-c:v", "libx264", "-crf", "12", "-preset", "fast", str(destino),
    ])


def armar_vuelta(ffmpeg: str, clips: list[Path], destino: Path) -> None:
    """Une los clips con transiciones. Se agrega la primera foto al final para que
    la última transición vuelva a ella, y se recorta una vuelta exacta: así el
    video empalma perfecto consigo mismo al repetirse."""
    secuencia = clips + [clips[0]]
    entradas, partes = [], []
    for clip in secuencia:
        entradas += ["-i", str(clip)]

    anterior = "[0:v]"
    for k in range(1, len(secuencia)):
        transicion = TRANSICIONES[(k - 1) % len(TRANSICIONES)]
        salida = f"[t{k}]"
        partes.append(
            f"{anterior}[{k}:v]xfade=transition={transicion}:"
            f"duration={DURACION_TRANSICION}:offset={k * SEGUNDOS_POR_FOTO}{salida}"
        )
        anterior = salida

    largo_vuelta = len(clips) * SEGUNDOS_POR_FOTO
    partes.append(
        f"{anterior}trim=start={DURACION_TRANSICION}:duration={largo_vuelta},"
        f"setpts=PTS-STARTPTS[v]"
    )
    ejecutar(ffmpeg, [
        *entradas, "-filter_complex", ";".join(partes), "-map", "[v]",
        "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(destino),
    ])


def armar_final(ffmpeg: str, vuelta: Path, destino: Path, cantidad_fotos: int) -> None:
    """Repite la vuelta y agrega un fundido desde/hacia negro al principio y al final."""
    total = cantidad_fotos * SEGUNDOS_POR_FOTO * VUELTAS
    ejecutar(ffmpeg, [
        "-stream_loop", str(VUELTAS - 1), "-i", str(vuelta),
        "-vf", f"fade=t=in:st=0:d=1,fade=t=out:st={total - 1.5}:d=1.5",
        "-t", str(total), "-c:v", "libx264", "-crf", "17", "-preset", "slow",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destino),
    ])


def leer_tamano(texto: str) -> tuple[int, int]:
    """Convierte "1080x1920" en (1080, 1920). FFmpeg exige medidas pares."""
    try:
        ancho, alto = (int(x) for x in texto.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError("usá el formato ANCHOxALTO, por ejemplo 1080x1920")
    if ancho < 2 or alto < 2 or ancho % 2 or alto % 2:
        raise argparse.ArgumentTypeError("el ancho y el alto tienen que ser pares y positivos")
    return ancho, alto


def leer_segundos(texto: str) -> float:
    """Los segundos por foto tienen que superar la duración de la transición."""
    try:
        valor = float(texto)
    except ValueError:
        raise argparse.ArgumentTypeError("tiene que ser un número")
    if valor <= DURACION_TRANSICION:
        raise argparse.ArgumentTypeError(f"tiene que ser mayor que {DURACION_TRANSICION:g}")
    return valor


def leer_positivo(texto: str) -> int:
    if not texto.isdigit() or int(texto) < 1:
        raise argparse.ArgumentTypeError("tiene que ser un entero mayor que 0")
    return int(texto)


def leer_opciones(args: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Genera un video con transiciones a partir de una carpeta de fotos.")
    p.add_argument("--fotos", type=Path, default=CARPETA_FOTOS, help="carpeta con las fotos")
    p.add_argument("--salida", type=Path, default=CARPETA_SALIDA, help="carpeta para los videos")
    p.add_argument("--tamano", type=leer_tamano, default=(ANCHO, ALTO), help="ANCHOxALTO, por ejemplo 1080x1920")
    p.add_argument("--segundos", type=leer_segundos, default=SEGUNDOS_POR_FOTO, help="segundos por foto")
    p.add_argument("--vueltas", type=leer_positivo, default=VUELTAS, help="cantidad de repeticiones")
    p.add_argument("--fps", type=leer_positivo, default=FPS, help="cuadros por segundo")
    return p.parse_args(args)


def main() -> None:
    global ANCHO, ALTO, SEGUNDOS_POR_FOTO, VUELTAS, FPS, CARPETA_FOTOS, CARPETA_SALIDA
    op = leer_opciones()
    ANCHO, ALTO = op.tamano
    SEGUNDOS_POR_FOTO, VUELTAS, FPS = op.segundos, op.vueltas, op.fps
    CARPETA_FOTOS, CARPETA_SALIDA = op.fotos, op.salida
    if not CARPETA_FOTOS.is_dir():
        sys.exit(f"No existe la carpeta de fotos: {CARPETA_FOTOS}")

    ffmpeg = buscar_ffmpeg()
    fotos = sorted(p for p in CARPETA_FOTOS.iterdir() if p.suffix.lower() in EXTENSIONES)
    if len(fotos) < 2:
        sys.exit("Necesito al menos 2 fotos en la carpeta 'fotos'.")
    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)
    print(f"Fotos encontradas: {len(fotos)}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        clips = []
        for i, foto in enumerate(fotos):
            print(f"  [{i + 1}/{len(fotos)}] {foto.name}")
            imagen = tmp / f"foto_{i:03d}.jpg"
            clip = tmp / f"clip_{i:03d}.mp4"
            preparar_foto(foto, imagen)
            crear_clip(ffmpeg, imagen, clip, acercar=(i % 2 == 0))
            clips.append(clip)

        print("Uniendo con transiciones...")
        vuelta = CARPETA_SALIDA / "vuelta_unica.mp4"
        armar_vuelta(ffmpeg, clips, vuelta)

    print(f"Armando el video final ({VUELTAS} vueltas)...")
    final = CARPETA_SALIDA / "presentacion.mp4"
    armar_final(ffmpeg, vuelta, final, len(fotos))

    total = round(len(fotos) * SEGUNDOS_POR_FOTO * VUELTAS)
    print(f"\nListo: {final}  ({total // 60} min {total % 60} s)")


if __name__ == "__main__":
    main()

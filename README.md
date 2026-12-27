# Generador de videos

Automatización en **Python + FFmpeg** que convierte una carpeta de fotos en un video listo para una pantalla o para redes: encuadre, zoom suave, transiciones y repetición sin cortes. Un proceso manual de edición pasa a ser un solo comando.

![Ejemplo del resultado](docs/ejemplo.gif)

> El ejemplo usa imágenes generadas para la demostración.

## Qué hace

- Ordena las fotos por nombre y corrige la orientación de las que vienen del celular.
- Encaja fotos verticales y horizontales **sin recortarlas**, sobre un fondo desenfocado de la misma imagen.
- Aplica zoom suave (Ken Burns) y alterna 12 transiciones.
- Exporta dos MP4 (H.264): la presentación completa con fundidos y una **vuelta única que empalma consigo misma**, para reproductores en modo repetición.

## Uso

Requiere Python 3.10 o superior y [FFmpeg](https://ffmpeg.org/) (en Windows: `winget install Gyan.FFmpeg`).

```bash
pip install -r requirements.txt
# Poné las fotos en la carpeta "fotos": 01.jpg, 02.jpg…
python generar_video.py
```

En Windows también alcanza con doble clic en `Generar video.bat`.

| Opción | Predeterminado | Ejemplo |
|---|---|---|
| `--fotos` / `--salida` | `fotos` / `salida` | `--fotos C:\evento` |
| `--tamano` | `1920x1280` (3:2) | `--tamano 1080x1920` para Reels |
| `--segundos` | `5` | `--segundos 3` |
| `--vueltas` | `4` | `--vueltas 1` |
| `--fps` | `30` | `--fps 25` |

## Banner animado

[`ejemplos/banner-hyperframes`](ejemplos/banner-hyperframes) es un prototipo de banner publicitario hecho con HTML, CSS y GSAP y renderizado a video con HyperFrames. La marca, los textos y los precios son ficticios.

```bash
cd ejemplos/banner-hyperframes
npm run dev      # vista previa
npm run render   # exporta el video
```

## Pruebas

```bash
python -m unittest tests/test_opciones.py
```

Cubren la validación de opciones y el encuadre de fotos. La exportación con FFmpeg se comprueba a mano.

## Contexto

La primera versión se usó para la pantalla de 3 × 2 m de un evento corporativo. Desarrollado por [Xavier Cuevas](https://github.com/Xavier-720) con asistencia de agentes de IA (Claude Code y Codex).

# Creador de Video de Graduación

App web local: subes fotos y música y genera un video con transiciones, movimiento (Ken Burns), títulos y fundidos.



## Requisitos

- Python 3.10+
- ffmpeg y ffprobe (`sudo apt install ffmpeg`)

## Instalación desde GitHub

```bash
git clone https://github.com/nullx5/Creador-de-Video-de-Graduacion.git video-graduacion
cd video-graduacion

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Arrancar

```bash
python3 app.py
```

Abre **http://localhost:8080** en el navegador.

Para detenerla: `Ctrl+C` o `pkill -f "python3 app.py"`.

## Uso

1. **Fotos**: arrástralas o haz clic. Se usan en el orden de la lista (usa ◀ ▶ para reordenar, ✕ para quitar).
2. **Música**: agrega una o varias canciones. Se reproducen en orden y se repiten en bucle si no alcanzan.
3. **Ajustes**: duración total, estilo de transiciones, calidad, duración de cada transición y los textos de inicio/cierre.
4. Pulsa **Crear video**. Verás el progreso en vivo.
5. Al terminar, reprodúcelo o pulsa **Descargar video**.

## Notas

- El render es local (ffmpeg); nada se sube a internet.
- Tiempo aproximado: 6 min de video ≈ 7–10 min en 1080p, menos en 720p.
- Con muchas fotos necesitas más duración: mínimo ≈ `12 + 3·fotos + 1.5·(fotos+1)` segundos.
- Límites: 150 fotos, 800 MB por envío, un render a la vez.
- Los trabajos quedan en `jobs/<id>/` (video y archivos subidos); puedes borrarlos cuando quieras.

## Vista de la app

![Creador de Video de Graduación](templates/creador%20de%20video%20de%20graduacion.png)

## Licencia

Distribuido bajo la licencia **MIT**. Consulta el archivo [LICENSE](LICENSE).

Desarrollado con asistencia de IA (opencode).

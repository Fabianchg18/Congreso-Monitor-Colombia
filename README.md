# Monitor legislativo Colombia
Prototipo local de seguimiento de dos transmisiones públicas. Transcribe audio en español con Faster Whisper, guarda segmentos en SQLite y actualiza un tablero Streamlit cada 10 segundos.

## Windows
Instalar Python 3.11 y FFmpeg (disponible en PATH). Abrir PowerShell en esta carpeta:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe monitor.py
```
En otra terminal:
```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```
Abrir http://localhost:8501. Cambiar los enlaces en config.json antes de iniciar. La primera ejecución descarga el modelo. Mantener el computador encendido. Ctrl+C detiene el proceso.

## Publicar código en GitHub
Crear un repositorio vacío y ejecutar:
```bash
git init
git add .
git commit -m "Monitor legislativo inicial"
git branch -M main
git remote add origin URL_DE_TU_REPOSITORIO
git push -u origin main
```
GitHub Pages no ejecuta este backend. No se publican bases de datos automáticamente.

## Limitaciones
Prototipo sin prueba integral con YouTube. La captura depende de la disponibilidad y permisos de la fuente y de yt-dlp; respetar términos y derechos de uso. No evita restricciones de acceso. El modelo CPU puede retrasarse si no procesa dos flujos a tiempo. Las fechas son de recepción del segmento, no minutos oficiales del video. No hay identificación de oradores ni clasificación fiable de votaciones; las alertas son coincidencias de palabras y requieren revisión humana. Exportación CSV únicamente. Reconexiones pueden perder o repetir fragmentos. No es una transcripción oficial.

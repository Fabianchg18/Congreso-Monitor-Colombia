import json
import sqlite3
import subprocess
import threading
import time
import re
import io
import wave
import select
import os

from datetime import datetime, timezone
from faster_whisper import WhisperModel
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "monitor.db"

with sqlite3.connect(DB) as c:
    c.execute("""
        CREATE TABLE IF NOT EXISTS segmentos (
            id INTEGER PRIMARY KEY,
            sala TEXT,
            fecha TEXT,
            texto TEXT,
            alerta TEXT
        )
    """)

print("Cargando modelo Whisper...", flush=True)

model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)

print("Modelo Whisper cargado correctamente", flush=True)

lock = threading.Lock()
N = 16000 * 2 * 15


def worker(sala, url):

    while True:

        descarga = None
        conversion = None

        try:

            print(f"{sala}: Iniciando descarga directa", flush=True)

            descarga = subprocess.Popen(
                [
                    "yt-dlp",
                    "--js-runtimes", "deno",
                    "--no-playlist",
                    "--socket-timeout", "30",
                    "--hls-prefer-native",
                    "--no-progress",
                    "-f", "bestaudio/best",
                    "-o", "-",
                    url
                ],
                stdout=subprocess.PIPE
            )

            conversion = subprocess.Popen(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-loglevel", "warning",
                    "-i", "pipe:0",
                    "-vn",
                    "-ac", "1",
                    "-ar", "16000",
                    "-f", "s16le",
                    "pipe:1"
                ],
                stdin=descarga.stdout,
                stdout=subprocess.PIPE
            )

            descarga.stdout.close()

            print(f"{sala}: Esperando audio PCM...", flush=True)

            while True:

                raw = bytearray()

                while len(raw) < N:

                    disponibles, _, _ = select.select(
                        [conversion.stdout], [], [], 60
                    )

                    if not disponibles:
                        raise TimeoutError(
                            "No se recibió audio durante 60 segundos"
                        )

                    bloque = os.read(
                        conversion.stdout.fileno(),
                        N - len(raw)
                    )

                    if not bloque:
                        break

                    raw.extend(bloque)

                if not raw:
                    raise RuntimeError(
                        "La fuente no entregó audio"
                    )

                if len(raw) % 2:
                    raw = raw[:-1]

                if not raw:
                    continue

                print(
                    f"{sala}: Audio recibido: {len(raw)} bytes",
                    flush=True
                )

                fecha = datetime.now(timezone.utc).isoformat()

                buf = io.BytesIO()

                with wave.open(buf, "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(16000)
                    w.writeframes(raw)

                buf.seek(0)

                print(
                    f"{sala}: Transcribiendo...",
                    flush=True
                )

                with lock:

                    segmentos, _ = model.transcribe(
                        buf,
                        language="es",
                        vad_filter=True,
                        beam_size=1
                    )

                    texto = " ".join(
                        s.text.strip() for s in segmentos
                    )

                if texto:

                    alerta = "Revisar" if re.search(
                        r"art[ií]culo|proposici[oó]n|votaci[oó]n|aprob|negad|elimin",
                        texto,
                        re.I
                    ) else ""

                    with sqlite3.connect(DB, timeout=30) as c:

                        c.execute(
                            """
                            INSERT INTO segmentos
                            (sala, fecha, texto, alerta)
                            VALUES (?, ?, ?, ?)
                            """,
                            (sala, fecha, texto, alerta)
                        )

                    print(sala, fecha, texto, flush=True)

                else:

                    print(
                        f"{sala}: Sin voz detectada",
                        flush=True
                    )

        except Exception as e:

            print(
                f"{sala}: ERROR: {e}",
                flush=True
            )

        finally:

            for proceso in [conversion, descarga]:

                if proceso is not None:

                    if proceso.poll() is None:
                        proceso.kill()

                    proceso.wait()

                    if proceso.stdout is not None:
                        proceso.stdout.close()

        print(
            f"{sala}: Reconectando en 15 segundos...",
            flush=True
        )

        time.sleep(15)


if __name__ == "__main__":

    configuracion = json.loads(
        (ROOT / "config.json").read_text(
            encoding="utf-8"
        )
    )

    threads = [
        threading.Thread(
            target=worker,
            args=item,
            daemon=True
        )
        for item in configuracion.items()
    ]

    for t in threads:
        t.start()

    print(
        "Monitoreo de Senado y Cámara iniciado",
        flush=True
    )

    try:

        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        pass

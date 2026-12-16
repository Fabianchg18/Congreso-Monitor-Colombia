import json
import sqlite3
import subprocess
import threading
import time
import re
import io
import wave

from datetime import datetime, timezone
from faster_whisper import WhisperModel
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "monitor.db"

print("Verificando dependencias...", flush=True)

for comando in [
    ["deno", "--version"],
    ["yt-dlp", "--version"],
    ["ffmpeg", "-version"]
]:
    try:
        resultado = subprocess.check_output(
            comando,
            stderr=subprocess.STDOUT,
            text=True
        )
        print(resultado.splitlines()[0], flush=True)

    except Exception as e:
        print(f"ERROR: {comando[0]}: {e}", flush=True)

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

N = 16000 * 2 * 30


def worker(sala, url):

    while True:

        p = None

        try:

            print(
                f"{sala}: Conectando con YouTube...",
                flush=True
            )

            audio = subprocess.check_output(
                [
                    "yt-dlp",
                    "--js-runtimes", "deno",
                    "--no-playlist",
                    "--socket-timeout", "30",
                    "-f", "bestaudio/best",
                    "-g", url
                ],
                text=True,
                timeout=90
            ).strip().splitlines()[0]

            print(
                f"{sala}: Fuente de audio encontrada",
                flush=True
            )

            p = subprocess.Popen(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-loglevel", "error",
                    "-rw_timeout", "30000000",
                    "-i", audio,
                    "-vn",
                    "-ac", "1",
                    "-ar", "16000",
                    "-f", "s16le",
                    "pipe:1"
                ],
                stdout=subprocess.PIPE
            )

            while True:

                print(
                    f"{sala}: Esperando audio de YouTube...",
                    flush=True
                )

                raw = p.stdout.read(N)

                print(
                    f"{sala}: Audio recibido: {len(raw)} bytes",
                    flush=True
                )

                if not raw:
                    break

                fecha = datetime.now(timezone.utc).isoformat()

                buf = io.BytesIO()

                with wave.open(buf, "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(16000)
                    w.writeframes(raw)

                buf.seek(0)

                print(
                    f"{sala}: Procesando audio con Whisper...",
                    flush=True
                )

                with lock:

                    segs, _ = model.transcribe(
                        buf,
                        language="es",
                        vad_filter=True
                    )

                    texto = " ".join(
                        s.text.strip() for s in segs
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

                    print(
                        sala,
                        fecha,
                        texto,
                        flush=True
                    )

                else:
                    print(
                        f"{sala}: No se detectó voz",
                        flush=True
                    )

        except Exception as e:

            print(
                f"{sala}: ERROR: {e}",
                flush=True
            )

        finally:

            if p is not None:

                if p.poll() is None:
                    p.kill()

                p.wait()

                if p.stdout is not None:
                    p.stdout.close()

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

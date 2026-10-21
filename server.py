import os
import sys
import json
import uuid
import time
import threading
import subprocess
import webbrowser
from pathlib import Path

from flask import Flask, request, jsonify, send_from_directory, Response
import soundfile as sf

app = Flask(__name__, static_folder="static")

BASE_DIR = Path(__file__).parent.absolute()
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "output"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

ATTENUATION_MAP = {"soft": 6, "medium": 20, "aggressive": 100}

tasks: dict = {}

_model = None
_df_state = None
_model_lock = threading.Lock()


def get_model():
    global _model, _df_state
    with _model_lock:
        if _model is None:
            from df.enhance import init_df
            _model, _df_state, _ = init_df()
        return _model, _df_state


def is_allowed_path(path):
    """True if path resolves to a location inside uploads/ or output/."""
    try:
        resolved = Path(path).resolve()
    except (OSError, ValueError):
        return False
    return any(
        resolved.is_relative_to(d.resolve()) for d in (UPLOAD_DIR, OUTPUT_DIR)
    )


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("file")
    if not file:
        return jsonify({"error": "No file provided"}), 400

    filename = file.filename or "audio.wav"
    if not filename.lower().endswith(".wav"):
        return jsonify({"error": "Solo se aceptan archivos WAV"}), 400

    file_id = str(uuid.uuid4())[:8]
    input_path = UPLOAD_DIR / f"{file_id}_{filename}"
    file.save(str(input_path))

    try:
        info = sf.info(str(input_path))
        duration = info.duration
        minutes = int(duration // 60)
        seconds = duration % 60
        duration_str = f"{minutes}:{seconds:05.2f}" if minutes else f"{seconds:.2f}s"
        channel_str = "Stereo" if info.channels == 2 else "Mono"

        return jsonify({
            "file_id": file_id,
            "filename": filename,
            "path": str(input_path),
            "duration": duration_str,
            "channels": channel_str,
            "samplerate": info.samplerate,
        })
    except Exception as e:
        input_path.unlink(missing_ok=True)
        return jsonify({"error": f"No se pudo leer el archivo: {e}"}), 400


@app.route("/process", methods=["POST"])
def process():
    data = request.get_json()
    file_path = data.get("path")
    level = data.get("level", "medium")
    filename = data.get("filename", "audio.wav")

    if file_path and not is_allowed_path(file_path):
        return jsonify({"error": "Ruta no permitida"}), 400

    if not file_path or not Path(file_path).exists():
        return jsonify({"error": "Archivo no encontrado"}), 400

    atten_lim_db = ATTENUATION_MAP.get(level, 20)
    task_id = str(uuid.uuid4())

    tasks[task_id] = {
        "progress": 0,
        "message": "Iniciando...",
        "status": "running",
        "output_path": None,
        "output_filename": None,
        "error": None,
        "done": False,
    }

    def set_progress(pct, msg):
        tasks[task_id]["progress"] = pct
        tasks[task_id]["message"] = msg

    def run():
        try:
            set_progress(5, "Cargando modelo...")

            from df.enhance import enhance
            from df.io import load_audio, save_audio

            model, df_state = get_model()
            set_progress(35, "Cargando audio...")

            audio, _ = load_audio(file_path, sr=df_state.sr())
            set_progress(50, "Aplicando reducción de ruido...")

            # Fake progress thread while enhance() blocks
            stop_fake = threading.Event()

            def fake_advance():
                current = 50.0
                while not stop_fake.is_set():
                    time.sleep(0.6)
                    if not stop_fake.is_set():
                        current = min(87.0, current + 0.7)
                        tasks[task_id]["progress"] = int(current)

            fake_t = threading.Thread(target=fake_advance, daemon=True)
            fake_t.start()

            enhanced = enhance(model, df_state, audio, atten_lim_db=atten_lim_db)

            stop_fake.set()
            fake_t.join(timeout=1)

            set_progress(90, "Guardando archivo...")

            stem = Path(filename).stem
            out_name = f"{stem}_denoised.wav"
            output_path = OUTPUT_DIR / out_name
            counter = 1
            while output_path.exists():
                out_name = f"{stem}_denoised_{counter}.wav"
                output_path = OUTPUT_DIR / out_name
                counter += 1

            save_audio(str(output_path), enhanced, df_state.sr())

            tasks[task_id].update({
                "progress": 100,
                "message": "¡Listo!",
                "status": "complete",
                "output_path": str(output_path),
                "output_filename": out_name,
                "done": True,
            })

        except Exception as e:
            import traceback
            tasks[task_id].update({
                "progress": 0,
                "message": str(e),
                "status": "error",
                "error": traceback.format_exc(),
                "done": True,
            })

    threading.Thread(target=run, daemon=True).start()
    return jsonify({"task_id": task_id})


@app.route("/progress/<task_id>")
def progress_stream(task_id):
    def generate():
        while True:
            task = tasks.get(task_id)
            if not task:
                yield f"data: {json.dumps({'error': 'Task not found', 'done': True})}\n\n"
                return
            yield f"data: {json.dumps(task)}\n\n"
            if task.get("done"):
                return
            time.sleep(0.3)

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@app.route("/open-folder", methods=["POST"])
def open_folder():
    data = request.get_json()
    path = data.get("path")
    if path and not is_allowed_path(path):
        return jsonify({"error": "Ruta no permitida"}), 400
    folder = str(Path(path).parent) if path else str(OUTPUT_DIR)
    subprocess.run(["open", folder])
    return jsonify({"success": True})


if __name__ == "__main__":
    port = 7892

    def open_browser():
        time.sleep(1.2)
        webbrowser.open(f"http://localhost:{port}")

    threading.Thread(target=open_browser, daemon=True).start()
    print(f"\n  Voice Denoiser → http://localhost:{port}\n")
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)

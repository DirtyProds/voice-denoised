# Voice Denoiser

A local web app for removing background noise from voice recordings using [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet), a state-of-the-art deep learning model for speech enhancement.

Runs locally in your browser. No cloud, no subscription, no data leaves your machine.

> **Note:** The user interface is currently in Spanish.

---

## Features

- **Drag & drop** WAV files — mono or stereo
- **Three noise reduction levels** — tuned for different use cases
- **Real-time progress bar** during processing
- **Output file** saved automatically with a `_denoised` suffix
- **Open in Finder** button to access the result instantly
- Fully offline after the first install and model download

---

## Requirements

- macOS (tested on macOS 13+; the **Open in Finder** button uses the macOS `open` command)
- [Homebrew](https://brew.sh)
- Python 3.11
- An internet connection on first run (Python packages and the model are downloaded once)

Install Python 3.11 if you don't have it:

```bash
brew install python@3.11
```

---

## Installation & Usage

**1. Clone the repository**

```bash
git clone https://github.com/DirtyProds/voice-denoised.git
cd voice-denoised
```

**2. Run the app**

```bash
./run.sh
```

On first launch, the script will:
- Create a Python 3.11 virtual environment in `.venv/`
- Install all dependencies (Flask, PyTorch, DeepFilterNet)
- Download the DeepFilterNet model (~70 MB, one-time only) the first time a file is processed
- Open the app in your default browser at `http://localhost:7892`

**3. Process a file**

1. Drag a WAV file onto the drop zone (or click to browse)
2. Select a noise reduction level
3. Click **Process audio**
4. When done, click **Open in Finder** to access the output file

---

## Noise Reduction Levels

The three levels control the `atten_lim_db` parameter of DeepFilterNet — the maximum attenuation applied to the noise floor.

| Level | Attenuation | Best for |
|---|---|---|
| **Soft** | 6 dB | Clean recordings with subtle room tone or light AC hum. Preserves natural ambience. |
| **Medium** | 20 dB | The recommended default. Handles typical office noise, fan hum, and mild background activity without artifacts. |
| **Aggressive** | 100 dB | Heavy noise environments — street recordings, loud HVAC, crowded spaces. Maximum cleanup, may introduce slight processing artifacts on very noisy material. |

**When in doubt, start with Medium.** If you hear residual noise, switch to Aggressive. If the voice sounds slightly processed or thin, step down to Soft.

---

## Recommended Use Cases

| Scenario | Suggested Level |
|---|---|
| Podcast dialogue recorded in a treated room | Soft |
| Interview or remote call with room noise | Medium |
| Voiceover with HVAC or ambient hum | Medium |
| Field recording with environmental noise | Aggressive |
| Documentary narration in an untreated space | Medium / Aggressive |
| Screen recording with keyboard and fan noise | Aggressive |

---

## Technical Stack

| Component | Technology |
|---|---|
| Backend | Python 3.11, Flask |
| Audio processing | [DeepFilterNet](https://github.com/Rikorose/DeepFilterNet) v0.5+ |
| Deep learning runtime | PyTorch + torchaudio |
| Audio I/O | SoundFile, df.io |
| Frontend | Vanilla HTML / CSS / JavaScript |
| Progress streaming | Server-Sent Events (SSE) |

The DeepFilterNet model runs entirely on CPU — no GPU required. Processing time scales with file duration; a 1-minute file typically takes 10–30 seconds depending on your hardware.

---

## Known Limitations

- **Optimized for speech, not music.** DeepFilterNet is trained on voice recordings. Applying it to music, sound effects, or mixed content will likely degrade the output.
- **WAV input only.** MP3, AAC, and other formats are not supported. Convert first with `ffmpeg` if needed:
  ```bash
  ffmpeg -i input.mp3 output.wav
  ```
- **No batch processing.** Files are processed one at a time.
- **Output is always 16-bit WAV** at DeepFilterNet's native sample rate (48 kHz). The original sample rate is not preserved if it differs.
- **First run is slow** due to the model download and PyTorch initialization. Subsequent runs start in seconds.

---

## Project Structure

```
voice-denoised/
├── run.sh           # Entry point — sets up venv and starts the server
├── server.py        # Flask backend (upload, process, SSE progress, open folder)
├── requirements.txt # Python dependencies
├── static/
│   └── index.html   # Single-file frontend
├── uploads/         # Temporary storage for uploaded files
└── output/          # Processed _denoised.wav files
```

---

## License

[MIT](LICENSE) © 2026 Daniel Candel

---

## Author

**Daniel Candel** — [github.com/DirtyProds](https://github.com/DirtyProds)

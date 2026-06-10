#!/bin/bash
set -e
cd "$(dirname "$0")"

PYTHON=python3.11

# Verify python3.11 is available
if ! command -v $PYTHON &> /dev/null; then
  echo "ERROR: python3.11 no encontrado."
  echo "Instálalo con: brew install python@3.11"
  exit 1
fi

VENV_PY=".venv/bin/python"
VENV_PIP=".venv/bin/pip"

# If the venv exists but torch is missing (incomplete install), start fresh
if [ -d ".venv" ] && ! "$VENV_PY" -c "import torch" 2>/dev/null; then
  echo "Entorno incompleto detectado (falta torch). Recreando venv..."
  rm -rf .venv
fi

# Create venv if needed
if [ ! -d ".venv" ]; then
  echo "Creando entorno virtual con $PYTHON..."
  $PYTHON -m venv .venv
fi

# Install / upgrade requirements (verbose so errors are visible)
echo "Instalando dependencias (puede tardar unos minutos la primera vez)..."
"$VENV_PIP" install --upgrade pip
"$VENV_PIP" install -r requirements.txt

echo ""
echo "  Iniciando Voice Denoiser..."
echo "  El modelo de DeepFilterNet se descarga automáticamente la primera vez (~70 MB)."
echo ""

exec "$VENV_PY" server.py

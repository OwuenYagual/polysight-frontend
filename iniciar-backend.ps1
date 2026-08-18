# Levanta el gateway (backend) de PolySight en modo real (remote).
# Ya no hace falta pegar variables de entorno: se leen automáticamente desde
# backend\.env. Solo necesitas tener instalados Python 3.11+ y uv una vez
# (ver Paso 0 de GUIA_PROBAR_INTERFAZ.md).
#
# Uso: clic derecho -> "Ejecutar con PowerShell", o desde una terminal:
#   .\iniciar-backend.ps1

$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\backend"

if (-not (Test-Path ".env")) {
    Write-Host "ERROR: no se encontró backend\.env. Copia .env.example a .env y" -ForegroundColor Red
    Write-Host "completa las rutas de los checkpoints antes de continuar." -ForegroundColor Red
    exit 1
}

Write-Host "Instalando/actualizando dependencias (uv sync --extra remote)..." -ForegroundColor Cyan
uv sync --extra remote

Write-Host ""
Write-Host "Iniciando el gateway en http://127.0.0.1:8000 (modo remote)..." -ForegroundColor Green
Write-Host "Deja esta ventana abierta mientras pruebas la interfaz. Ctrl+C para detener." -ForegroundColor Yellow
Write-Host ""

uv run uvicorn polysight_api.app:app --host 127.0.0.1 --port 8000

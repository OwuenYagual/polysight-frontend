# Levanta el cliente web (frontend) de PolySight.
# Ejecuta esto en una ventana de PowerShell DISTINTA a la del backend
# (iniciar-backend.ps1), con ambas abiertas al mismo tiempo.
#
# Uso: clic derecho -> "Ejecutar con PowerShell", o desde una terminal:
#   .\iniciar-frontend.ps1

$ErrorActionPreference = "Stop"
Set-Location "$PSScriptRoot\frontend"

Write-Host "Instalando/actualizando dependencias (pnpm install)..." -ForegroundColor Cyan
pnpm install

Write-Host ""
Write-Host "Iniciando el cliente web..." -ForegroundColor Green
Write-Host "Cuando aparezca 'Local: http://localhost:XXXX/', ábrelo en tu navegador." -ForegroundColor Yellow
Write-Host ""

pnpm dev

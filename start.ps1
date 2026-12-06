$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$DistIndex = Join-Path $FrontendDir "dist\index.html"

if (-not (Test-Path $DistIndex)) {
    Write-Host "[AlphaSight] 检测到尚未构建前端，正在执行 npm run build..." -ForegroundColor Cyan
    Push-Location $FrontendDir
    try {
        npm run build
    } finally {
        Pop-Location
    }
}

Write-Host "[AlphaSight] 启动 FastAPI 服务 -> http://127.0.0.1:8000" -ForegroundColor Green
Push-Location $BackendDir
try {
    uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
} finally {
    Pop-Location
}

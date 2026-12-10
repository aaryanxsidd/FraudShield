$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

# Ensure Docker Desktop binaries & credential helper are on PATH in current session
foreach ($dockerBin in @(
    "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin",
    "$env:ProgramFiles\Docker\Docker\resources\bin"
)) {
    if ((Test-Path $dockerBin) -and ($env:PATH -notlike "*$dockerBin*")) {
        $env:PATH = "$dockerBin;$env:PATH"
    }
}

if (-not (Test-Path "backend\Dockerfile") -or -not (Test-Path "frontend\Dockerfile")) {
    throw "Missing backend\Dockerfile or frontend\Dockerfile inside '$ProjectRoot'."
}

Write-Host "1. Checking Docker CLI and daemon..." -ForegroundColor Cyan
docker --version | Out-Host
docker info | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Docker daemon is not running. Launch Docker Desktop and wait until it says 'Engine running'."
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example" -ForegroundColor Yellow
}

Write-Host "2. Building and starting PostgreSQL 16 + FastAPI + React containers..." -ForegroundColor Cyan
docker compose up -d --build
if ($LASTEXITCODE -ne 0) {
    throw "docker compose up failed."
}

Write-Host "3. Waiting for FastAPI health endpoint (Alembic + ML seed may take ~20-40s on first boot)..." -ForegroundColor Cyan
$healthy = $false
for ($i = 1; $i -le 40; $i++) {
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health" -Method Get -TimeoutSec 3
        if ($health.status -eq "healthy" -and $health.database.connected -eq $true) {
            $healthy = $true
            break
        }
    } catch {
        Start-Sleep -Seconds 3
    }
}

if (-not $healthy) {
    docker compose logs --tail=60 backend
    throw "Backend did not become healthy in time."
}

Write-Host "4. Verifying PostgreSQL dialect & QueuePool connection pooling..." -ForegroundColor Cyan
Write-Host ("   Dialect:    " + $health.database.pool.dialect)
Write-Host ("   Pool Class: " + $health.database.pool.pool_class)
Write-Host ("   Pool Size:  " + $health.database.pool.pool_size)
Write-Host ("   ML Model:   " + $health.ml_model.active_version)

if ($health.database.pool.dialect -ne "postgresql") {
    throw "Expected postgresql dialect, got $($health.database.pool.dialect)"
}

Write-Host "5. Verifying Auth, Analytics CTEs & Frontend..." -ForegroundColor Cyan
$loginBody = @{ email = "admin@fraudshield.bank"; password = "Admin@FraudShield2026" } | ConvertTo-Json
$login = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/auth/login" -Method Post -ContentType "application/json" -Body $loginBody
$headers = @{ Authorization = "Bearer $($login.access_token)" }

$overview = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/analytics/overview" -Headers $headers
Write-Host ("   Seeded Transactions: " + $overview.total_transactions)
Write-Host ("   Suspicious Flagged:  " + $overview.suspicious_transaction_count)

$fe = Invoke-WebRequest -Uri "http://127.0.0.1:3000" -UseBasicParsing -TimeoutSec 5
Write-Host ("   Frontend HTTP:       " + $fe.StatusCode)

Write-Host "`nALL DOCKER + POSTGRESQL CHECKS PASSED!" -ForegroundColor Green
Write-Host "Frontend: http://localhost:3000 | Swagger: http://localhost:8000/docs" -ForegroundColor Green

# Sobe o IdP local e o MCP em modo producao. Nao commite tokens.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { $Python = "python" }

& $Python (Join-Path $Root "scripts\local_idp.py") ensure | Out-Null
$idp = Get-NetTCPConnection -LocalPort 8788 -State Listen -ErrorAction SilentlyContinue
if (-not $idp) {
    Start-Process -FilePath $Python -ArgumentList @((Join-Path $Root "scripts\local_idp.py"), "serve") -WorkingDirectory $Root -WindowStyle Hidden
    $deadline = (Get-Date).AddSeconds(10)
    do {
        Start-Sleep -Milliseconds 200
        $idp = Get-NetTCPConnection -LocalPort 8788 -State Listen -ErrorAction SilentlyContinue
    } while (-not $idp -and (Get-Date) -lt $deadline)
    if (-not $idp) { throw "IdP local nao subiu em 127.0.0.1:8788" }
}

& $Python (Join-Path $Root "scripts\local_idp.py") mint-all | Out-Null

$env:GOV_DEMO = "0"
$env:GOV_OIDC_JWKS_URI = "http://127.0.0.1:8788/jwks"
$env:GOV_OIDC_ISSUER = "http://127.0.0.1:8788"
$env:GOV_OIDC_AUDIENCE = "gov-artifact-mcp"
$env:GOV_OIDC_SSRF_SAFE = "0"
if (-not $env:GOV_SECRET_DATAROOM) { $env:GOV_SECRET_DATAROOM = "local-dataroom-secret" }

Write-Host "IdP: http://127.0.0.1:8788/jwks"
Write-Host "Tokens de persona em data\idp\tokens.json (nao commitar)."
Write-Host "Defina GOV_MCP_DEV_TOKEN com o JWT da persona antes de abrir o cliente MCP."
& $Python -m gov_artifact_mcp serve

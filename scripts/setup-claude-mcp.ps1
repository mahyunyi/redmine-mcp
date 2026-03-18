[CmdletBinding()]
param(
    [string]$Name = "redmine-wiki-mcp",
    [ValidateSet("local", "project", "user")]
    [string]$Scope = "local",
    [switch]$Remove
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Require-Command {
    param([Parameter(Mandatory = $true)][string]$CommandName)
    if (-not (Get-Command $CommandName -ErrorAction SilentlyContinue)) {
        throw "Missing required command: $CommandName"
    }
}

function Test-EnvVarValue {
    param(
        [Parameter(Mandatory = $true)][string]$Key,
        [Parameter(Mandatory = $true)][string]$Path
    )

    foreach ($line in Get-Content -LiteralPath $Path) {
        if ($line -match '^\s*#' -or $line -match '^\s*$') {
            continue
        }

        $pattern = "^\s*$([regex]::Escape($Key))\s*=\s*(.*)$"
        if ($line -match $pattern) {
            $value = $Matches[1].Trim()
            if ($value -match '\s+#') {
                $value = ($value -replace '\s+#.*$', '')
            }
            $value = $value.Trim().Trim('"').Trim("'")
            if ($value.Length -gt 0) {
                return $true
            }
        }
    }
    return $false
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = (Resolve-Path (Join-Path $scriptDir "..")).Path
$envFile = Join-Path $repoRoot ".env"
$imageTag = "redmine-wiki-mcp:local"

Require-Command -CommandName "claude"

if ($Remove) {
    Write-Host "Removing Claude MCP server '$Name' (if present)..."
    try {
        & claude mcp remove $Name *> $null
    } catch {
    }
    Write-Host "Done."
    exit 0
}

Require-Command -CommandName "docker"

if (-not (Test-Path -LiteralPath $envFile)) {
    throw "Missing $envFile. Copy .env.example to .env and set required values first."
}

if (-not (Test-EnvVarValue -Key "REDMINE_BASE_URL" -Path $envFile)) {
    throw "Missing or empty REDMINE_BASE_URL in $envFile"
}

if (-not (Test-EnvVarValue -Key "REDMINE_API_KEY" -Path $envFile)) {
    throw "Missing or empty REDMINE_API_KEY in $envFile"
}

Write-Host "Building Docker image $imageTag..."
& docker build -t $imageTag $repoRoot
if ($LASTEXITCODE -ne 0) {
    throw "docker build failed with exit code $LASTEXITCODE"
}

Write-Host "Removing existing Claude MCP registration '$Name' (if present)..."
try {
    & claude mcp remove $Name *> $null
} catch {
}

Write-Host "Registering Claude MCP server '$Name' (scope: $Scope)..."
$addArgs = @(
    "mcp", "add", $Name, "--scope", $Scope, "--",
    "docker", "run", "--rm", "-i", "--env-file", $envFile, $imageTag
)
& claude @addArgs
if ($LASTEXITCODE -ne 0) {
    throw "claude mcp add failed with exit code $LASTEXITCODE"
}

Write-Host "Registered. Current config:"
& claude mcp get $Name

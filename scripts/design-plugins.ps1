[CmdletBinding()]
param(
    [ValidateSet('plan', 'install', 'ensure', 'status', 'serve', 'sample', 'create', 'feedback')]
    [string]$Mode = 'plan',
    [string]$Container = 'hermes-dev',
    [string]$Decisions,
    [string]$ReviewId
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$RepoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path

function ConvertTo-ComparableHostPath {
    param([Parameter(Mandatory=$true)][string]$Value)
    $p = $Value.Replace('\', '/').TrimEnd('/')
    # Docker Desktop may report bind sources in Linux-normalized form.
    if ($p -match '^/(?:run/desktop/mnt/host|host_mnt|mnt)/([A-Za-z])(?:/(.*))?$') {
        $tail = ''
        if ($Matches.ContainsKey(2)) { $tail = $Matches[2] }
        $p = $Matches[1] + ':/' + $tail
    }
    return $p.TrimEnd('/')
}

function Resolve-ContainerPath {
    param([Parameter(Mandatory=$true)][string]$HostPath, [object[]]$Mounts)
    $resolved = (Resolve-Path -LiteralPath $HostPath).Path
    $path = ConvertTo-ComparableHostPath $resolved
    $matchesFound = @()
    foreach ($mount in $Mounts) {
        if ($mount.Type -ne 'bind') { continue }
        $source = ConvertTo-ComparableHostPath ([string]$mount.Source)
        if ($path.Equals($source, [StringComparison]::OrdinalIgnoreCase) -or
            $path.StartsWith($source + '/', [StringComparison]::OrdinalIgnoreCase)) {
            $suffix = $path.Substring($source.Length)
            $matchesFound += [PSCustomObject]@{
                Length = $source.Length
                Path = ([string]$mount.Destination).TrimEnd('/') + $suffix
            }
        }
    }
    if ($matchesFound.Count -eq 0) {
        throw 'The requested path is not covered by an existing Docker bind mount. No mount was changed.'
    }
    $ordered = @($matchesFound | Sort-Object Length -Descending)
    if ($ordered.Count -gt 1 -and $ordered[0].Length -eq $ordered[1].Length -and $ordered[0].Path -ne $ordered[1].Path) {
        throw 'Ambiguous bind mapping. No path was guessed.'
    }
    return $ordered[0].Path
}

function Assert-LocalDockerEndpoint {
    param([Parameter(Mandatory=$true)][string]$Endpoint)
    # Only Windows local named pipes: remote tcp/ssh contexts have another localhost.
    if ($Endpoint -notmatch '^npipe:/+\./pipe/[^/\r\n]+$') {
        throw 'A local Windows Docker Desktop named-pipe endpoint is required. Remote or unknown Docker endpoints are not used.'
    }
}

function Assert-LocalReviewPort {
    param([object[]]$Bindings)
    if ($null -eq $Bindings -or $Bindings.Count -ne 1 -or
        $Bindings[0].HostIp -ne '127.0.0.1' -or $Bindings[0].HostPort -ne '8790') {
        throw 'Required mapping: 127.0.0.1:8790:8790. Apply compose.yml through the normal updater first; no restart was attempted.'
    }
}

function Test-LocalReviewHealth {
    try {
        $reply = Invoke-RestMethod -Uri 'http://127.0.0.1:8790/healthz' -Method Get -MaximumRedirection 0 -TimeoutSec 2 -ErrorAction Stop
        return ($reply.ok -is [bool] -and $reply.ok -and $reply.service -is [string] -and $reply.service -ceq 'mock-review')
    } catch { return $false }
}

if ($Mode -eq 'plan') {
    Get-Content -Raw -LiteralPath (Join-Path $RepoRoot 'shared/design-plugins/hermes-pack.yaml')
    Write-Output '[DESIGN] Plan only. No installation, configuration changes or container restart.'
    exit 0
}

$Docker = Get-Command docker -ErrorAction Stop
if (-not [string]::IsNullOrWhiteSpace($env:DOCKER_HOST) -and [string]::IsNullOrWhiteSpace($env:DOCKER_CONTEXT)) {
    Assert-LocalDockerEndpoint -Endpoint $env:DOCKER_HOST
} else {
    $contextName = & $Docker context show
    if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve the current Docker context.' }
    $endpointJson = & $Docker context inspect ($contextName -join '').Trim() --format '{{json .Endpoints.docker.Host}}'
    if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect the Docker context endpoint.' }
    $endpoint = ($endpointJson -join "`n") | ConvertFrom-Json
    Assert-LocalDockerEndpoint -Endpoint ([string]$endpoint)
}
$state = & $Docker inspect --format '{{.State.Running}}' $Container
if ($LASTEXITCODE -ne 0 -or ($state -join '').Trim() -ne 'true') {
    throw 'The selected container is not running. No container was started or recreated.'
}
# Use the same immutable helper and pack as s6, even outside a workspace bind.
$root = '/opt/devkit'
if ($Mode -in @('create','sample')) {
    $mountJson = & $Docker inspect --format '{{json .Mounts}}' $Container
    if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect container mounts.' }
    $mounts = @((($mountJson -join "`n") | ConvertFrom-Json))
    $root = Resolve-ContainerPath -HostPath $RepoRoot -Mounts $mounts
}

# Only loopback publishing is accepted, independently of dashboard/API bindings.
$portsJson = & $Docker inspect --format '{{json .NetworkSettings.Ports}}' $Container
if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect container port bindings.' }
$ports = ($portsJson -join "`n") | ConvertFrom-Json
$property = $ports.PSObject.Properties['8790/tcp']
$bindings = @()
if ($null -ne $property -and $null -ne $property.Value) { $bindings = @($property.Value) }
Assert-LocalReviewPort -Bindings $bindings

$dockerArgs = @('exec')
# Keep automatic setup noninteractive. Optional hosting secrets stay empty;
# native consent refusals must be resolved via an interactive install.
if ($Mode -in @('install', 'serve') -and
    -not [Console]::IsInputRedirected -and -not [Console]::IsOutputRedirected) {
    $dockerArgs += '-it'
}
$dockerArgs += @('--user', 'hermes', '--env', 'HOME=/opt/data', '--workdir', $root, $Container,
    '/opt/hermes/.venv/bin/python', '/opt/devkit/scripts/design_plugins.py', $Mode)
if ($Mode -eq 'create') {
    if ([string]::IsNullOrWhiteSpace($Decisions)) { throw '-Decisions is required for create.' }
    $dockerArgs += @('--decisions', (Resolve-ContainerPath -HostPath $Decisions -Mounts $mounts))
}
if ($Mode -eq 'feedback') {
    if ($ReviewId -notmatch '^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$') { throw 'A valid -ReviewId is required.' }
    $dockerArgs += @('--review-id', $ReviewId)
}
# Exit 20 means an explicit user opt-out. Never turn it into a forced install.
$PSNativeCommandUseErrorActionPreference = $false
& $Docker @dockerArgs
$result = $LASTEXITCODE
if ($Mode -eq 'status') {
    $reachable = Test-LocalReviewHealth
    Write-Host "[DESIGN] Windows loopback health: $reachable"
    if (-not $reachable -and $result -eq 0) { throw 'Mock Review is not reachable through the local Windows port.' }
}
if ($Mode -eq 'ensure' -and $result -in @(0,20)) {
    $action = if ($result -eq 0) { 'start' } else { 'stop' }
    # Only the fixed image-owned s6 control command runs as root.
    & $Docker exec --user root $Container /opt/devkit/bin/devkit-review $action
    if ($LASTEXITCODE -ne 0) { throw "Cannot $action the Mock Review s6 service." }
    if ($action -eq 'stop') {
        Write-Host '[SKIP] Mock Review explicitly disabled. The supervised board is off.'
        return
    }
    $deadline = [DateTime]::UtcNow.AddSeconds(60)
    do {
        if (Test-LocalReviewHealth) {
            Write-Host '[PASS] Mock Review CLI and Windows loopback health verified.'
            return
        }
        Start-Sleep -Seconds 1
    } while ([DateTime]::UtcNow -lt $deadline)
    throw 'Mock Review did not report healthy on 127.0.0.1:8790. Check Docker logs and -Mode status.'
}
if ($result -ne 0) {
    if ($Mode -eq 'ensure') {
        throw "Design operation failed (exit $result). Check the error above. If Hermes requires consent, use -Mode install interactively, then retry UpdateKit."
    }
    throw "Design operation failed (exit $result). Check the diagnostic above. No automatic cleanup was performed."
}

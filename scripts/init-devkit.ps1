#requires -Version 5.1
[CmdletBinding()]
param(
    [string]$Container = 'hermes-dev',
    [ValidateSet('plan','configure-plan','status','migrate')][string]$Mode = 'status',
    [string]$SkillsRoot = '/opt/custom-skills',
    [string]$ImageReference
)
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

if ($Mode -eq 'status') {
    & docker exec --user hermes $Container /opt/hermes/.venv/bin/python /opt/devkit/bin/devkit_default_profile.py status --skills-root $SkillsRoot
    if ($LASTEXITCODE -ne 0) { throw 'DevKit configuration is not ready; inspect the container logs.' }
    return
}
if ([string]::IsNullOrWhiteSpace($ImageReference)) { throw 'Explicit DevKit image reference required.' }
if ($Mode -eq 'migrate') {
    # Never archive a live container's profile tree. The migration script retains
    # transaction locks, active-task checks, backups and collision handling.
    $Running = & docker inspect --format '{{.State.Running}}' $Container
    if ($LASTEXITCODE -ne 0 -or ([string]$Running).Trim() -ne 'false') {
        throw 'Stop the existing container before explicit legacy migration.'
    }
    # Run only the migration process; never start services in this temporary container.
    & docker run --rm --network none --user hermes --volumes-from $Container `
        --entrypoint /opt/hermes/.venv/bin/python $ImageReference `
        /opt/devkit/bin/devkit_default_profile.py apply --boot --data-root /opt/data --skills-root $SkillsRoot
    if ($LASTEXITCODE -ne 0) { throw 'Legacy migration failed; inspect the preserved journal and backups.' }
    return
}

# Read-only planning works against old or new images, even when the container is stopped.
$Source = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'devkit_default_profile.py') -Raw -Encoding UTF8
$PreviousEncoding = $OutputEncoding
try {
    $OutputEncoding = New-Object System.Text.UTF8Encoding($false)
    $Source | & docker run --rm -i --read-only --network none --user hermes `
        --volumes-from ($Container + ':ro') --env PYTHONDONTWRITEBYTECODE=1 `
        --entrypoint /opt/hermes/.venv/bin/python $ImageReference - $Mode `
        --data-root /opt/data --skills-root $SkillsRoot
    if ($LASTEXITCODE -ne 0) { throw 'Read-only DevKit plan failed; no automatic legacy migration.' }
}
finally { $OutputEncoding = $PreviousEncoding }

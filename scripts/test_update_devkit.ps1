#requires -Version 5.1
# No Docker daemon, remote Git, .env or user data access. Exercise the real updater orchestration.
Set-StrictMode -Version 2.0
$ErrorActionPreference='Stop'
$Root=Split-Path -Parent $PSScriptRoot
$OriginalLocal=$env:LOCALAPPDATA
$OriginalContext=$env:DOCKER_CONTEXT
$env:DOCKER_CONTEXT='fixture-desktop'
$OriginalHistoryExists=Test-Path Env:HERMES_DEVKIT_UPDATE_HISTORY_ROOT
$OriginalHistory=$env:HERMES_DEVKIT_UPDATE_HISTORY_ROOT
$FixtureHistoryRoot=Join-Path ([IO.Path]::GetTempPath()) ('devkit-updater-evidence-test-'+[Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($FixtureHistoryRoot)
$env:LOCALAPPDATA='C:\Users\fixture\AppData\Local'
$global:FixtureCalls=New-Object System.Collections.ArrayList
$global:FixtureMode='normal'
$global:FixtureRecreated=$false
$global:FixtureBuildComplete=$false
$global:FixtureOldDigest="sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
$global:FixtureNewDigest="sha256:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
$global:FixtureLegacyDigest="sha256:cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc"
$global:FixtureMounts=@(
    [pscustomobject]@{Type='volume';Name='keep-me';Source='/var/lib/docker/volumes/keep-me/_data';Destination='/opt/data';RW=$true;Propagation=''},
    [pscustomobject]@{Type='bind';Source='D:/workspace';Destination='/workspace';RW=$true;Propagation='rprivate'},
    [pscustomobject]@{Type='bind';Source='E:/outside';Destination='/outside';RW=$false;Propagation='rprivate'}
)
$global:FixtureDevKitBinds=@(
    @{Destination='/opt/custom-skills'; Before='D:\workspace\hermes-agent-devkit\custom-skills'; After='/run/desktop/mnt/host/d/workspace/hermes-agent-devkit/custom-skills'},
    @{Destination='/opt/data/shared'; Before='D:\workspace\hermes-agent-devkit\shared'; After='/run/desktop/mnt/host/d/workspace/hermes-agent-devkit/shared'}
)
$global:FixtureRoot=$Root
function global:Assert-FixtureBeforeEvidence {
    if ($global:FixtureMode -like 'history-unavailable*') { return }
    $Saved=@(Get-ChildItem -LiteralPath $global:FixtureRunHistory -Filter 'before.json' -Recurse -File)
    if ($Saved.Count -ne 1) { throw 'Before mount evidence was not saved before a build/preflight/runtime operation' }
}
function global:git {
    $A=@($args); $global:LASTEXITCODE=0
    [void]$global:FixtureCalls.Add('git '+($A -join ' '))
    switch ($A[0]) {
        'rev-parse' { if ($A[1] -eq '--show-toplevel') {$global:FixtureRoot} else {'fixture-sha'} }
        'ls-tree' {
            if ($A -contains 'custom-skills' -or $A -contains 'shared' -or
                $A -notcontains 'custom-skills/_lib/process_execution.py' -or $A -notcontains 'shared/design-plugins') {
                throw 'Mounted and image-backed skills were not distinguished'
            }
            if ($global:FixtureMode -eq 'image-input') { 'changed-tree' } else { 'same-tree' }
        }
        'status' { if ($global:FixtureMode -eq 'dirty') {' M user-file.txt'} }
        'branch' { 'refactor/devkit-only-runtime' }
        default { throw 'Unexpected Git mutation in readonly fixture' }
    }
}
function Invoke-RestMethod {
    [CmdletBinding()]
    param([string]$Uri, [string]$Method, [int]$MaximumRedirection=-1, [int]$TimeoutSec)
    [void]$global:FixtureCalls.Add("HTTP $Method $Uri $MaximumRedirection $TimeoutSec")
    if ($global:FixtureMode -eq 'health-retry') {
        switch (@($global:FixtureCalls -like 'HTTP *').Count) {
            1 { return [pscustomobject]@{ok=$true;service='another-server'} }
            2 { return [pscustomobject]@{ok='true';service='mock-review'} }
        }
    }
    return [pscustomobject]@{ok=$true;service='mock-review'}
}
function global:docker {
    $A=@($args); $global:LASTEXITCODE=0
    [void]$global:FixtureCalls.Add('docker '+($A -join ' '))
    if ($A[0] -eq 'info') { 'fixture'; return }
    if ($A[0] -eq 'context') {
        if ($A[1] -eq 'show') { 'fixture-desktop'; return }
        if ($A[1] -eq 'inspect' -and $A[2] -eq 'fixture-desktop') {
            '"npipe:////./pipe/dockerDesktopLinuxEngine"'; return
        }
        throw 'Unexpected Docker context query'
    }
    if ($global:FixtureMode -eq 'first-run' -and -not $global:FixtureStarted) {
        if ($A[0] -eq 'inspect') { $global:LASTEXITCODE=1; return }
        if ($A[0] -eq 'container' -and $A[1] -eq 'ls') { return }
    }
    $Id=if ($global:FixtureRecreated) {'fixture-after'} else {'fixture-before'}
    if ($A[0] -eq 'inspect') {
        if ($A[1] -eq '--format') {
            if (-not $global:FixtureStarted -or $A[-1] -cne $Id) { throw 'Design inspection must use the updated container ID' }
            if ($A[2] -ceq '{{.State.Running}}') { 'true'; return }
            if ($A[2] -ceq '{{json .NetworkSettings.Ports}}') {
                $Ip=if ($global:FixtureMode -eq 'bad-port') { '0.0.0.0' } else { '127.0.0.1' }
                @{'8790/tcp'=@(@{HostIp=$Ip;HostPort='8790'})} | ConvertTo-Json -Depth 4 -Compress
                return
            }
            throw 'Unexpected Docker inspect format'
        }
        $Mounts=$global:FixtureMounts
        if ($global:FixtureMode -in @('mount-mismatch','history-unavailable-mismatch') -and $global:FixtureRecreated) {
            $Mounts=@([pscustomobject]@{Type='volume';Name='wrong-volume';Source='/wrong';Destination='/opt/data';RW=$true;Propagation=''})+$Mounts[1..2]
        }
        if ($global:FixtureMode -eq 'mount-case-mismatch' -and $global:FixtureRecreated) {
            $Mounts=@($Mounts[0],[pscustomobject]@{Type='bind';Source='/run/desktop/mnt/host/d/Workspace';Destination='/workspace';RW=$true;Propagation='rprivate'},$Mounts[2])
        }
        if ($global:FixtureMode -eq 'desktop-bind-aliases') {
            foreach ($Bind in $global:FixtureDevKitBinds) {
                $Source=if ($global:FixtureRecreated) { $Bind.After } else { $Bind.Before }
                $Mounts+=[pscustomobject]@{Type='bind';Source=$Source;Destination=$Bind.Destination;RW=$false;Propagation='rprivate'}
            }
        }
        $Image=if ($global:FixtureRecreated) {$global:FixtureNewDigest} else {$global:FixtureLegacyDigest}
        $Labels=@{secret='never-store-label-secret'}
        if ($global:FixtureMode -in @('reuse','stopped','env-change','check','force','image-input','tag-missing',
                                      'disabled','install-fail','start-fail','bad-port','health-retry')) {
            if (-not $global:FixtureRecreated) { $Image=$global:FixtureOldDigest }
            $Labels['io.hermes-devkit.build-inputs']=$global:SavedKey
            $Labels['com.docker.compose.config-hash']='a'*64
        }
        $Running=$global:FixtureMode -ne 'stopped' -or $global:FixtureStarted
        ConvertTo-Json -InputObject @([pscustomobject]@{
            Id=$Id;Image=$Image;Mounts=$Mounts;State=[pscustomobject]@{Running=$Running}
            Config=[pscustomobject]@{WorkingDir='/workspace';Env=@('TOKEN=never-store-env-secret','GATEWAY_MULTIPLEX_PROFILES=true');Labels=$Labels}
        }) -Depth 10 -Compress
        return
    }
    if ($A[0] -eq 'image' -and $A[1] -eq 'inspect') {
        if ($A[-1] -eq $global:FixtureLegacyDigest) {
            # The original image is untagged/pruned, as on the user's PC.
            $global:LASTEXITCODE=1; return
        }
        if ($A[-1] -ne 'hermes-dev:0.1.0') { throw "Unexpected image lookup: $($A[-1])" }
        if (-not $global:FixtureBuildComplete -and $global:FixtureMode -in @('image-missing-before-build','tag-missing')) {
            $global:LASTEXITCODE=1; return
        }
        if ($global:FixtureBuildComplete -and $global:FixtureMode -eq 'image-missing-after-build') {
            $global:LASTEXITCODE=1; return
        }
        if ($global:FixtureBuildComplete) { $global:FixtureNewDigest }
        else { $global:FixtureOldDigest }
        return
    }
    if ($A[0] -eq 'compose') {
        if ($A -contains '--hash=hermes') {
            if ($global:FixtureMode -eq 'env-change') { 'hermes '+('b'*64) } else { 'hermes '+('a'*64) }
            return
        }
        if ($A -contains '--format') {
            [pscustomobject]@{services=[pscustomobject]@{hermes=[pscustomobject]@{
                container_name='fixture-hermes';build=@{context='.'};working_dir='/workspace';image='hermes-dev:0.1.0';
                environment=[pscustomobject]@{HERMES_CONTAINER_CUSTOM_SKILLS_PATH='/opt/custom-skills'};
                volumes=@([pscustomobject]@{target='/opt/data'},[pscustomobject]@{target='/workspace'})
            }}} | ConvertTo-Json -Depth 10 -Compress
        }
        if ($A -contains 'build') {
            Assert-FixtureBeforeEvidence
            $Override=Get-Content -LiteralPath $A[[Array]::IndexOf($A,'build')-1] -Raw | ConvertFrom-Json
            $Key=$Override.services.hermes.build.labels.'io.hermes-devkit.build-inputs'
            if ($Key -notmatch '^[0-9a-f]{64}$') { throw 'Image build key missing' }
            if ($global:FixtureMode -eq 'normal') { $global:SavedKey=$Key }
            if ($global:FixtureMode -eq 'build-fail') {$global:LASTEXITCODE=1}
            else {$global:FixtureBuildComplete=$true}
        }
        if ($A -contains 'up') {
            Assert-FixtureBeforeEvidence
            if ($A -notcontains '--wait' -or $A -notcontains '--no-build') { throw 'Compose readiness or no-build flag missing' }
            $global:FixtureStarted=$true
            $global:FixtureRecreated=$A -notcontains '--no-recreate'
            if ($global:FixtureMode -eq 'boot-fail') { $global:LASTEXITCODE=1 }
        }
        return
    }
    if ($A[0] -eq 'run') {
        Assert-FixtureBeforeEvidence
        if ($A -notcontains '--read-only' -or $A -notcontains 'none' -or $A -notcontains 'fixture-hermes:ro') {
            throw 'Migration plan was not readonly/network-free'
        }
        $Entry=[Array]::IndexOf($A,'--entrypoint')
        if ($Entry -lt 0) { throw 'Migration subprocess entrypoint was not explicit' }
        $ActualImage=$A[$Entry+2]
        $Expected=if ($global:FixtureBuildComplete) {$global:FixtureNewDigest} else {$global:FixtureOldDigest}
        if ($ActualImage -ne $Expected -or $A -notcontains 'configure-plan') { throw 'Expected exactly the new-image configuration plan' }
        if ($global:FixtureMode -eq 'legacy-config') {$global:LASTEXITCODE=1}
        return
    }
    if ($A[0] -eq 'stop') { Assert-FixtureBeforeEvidence; return }
    if ($A[0] -eq 'exec') {
        if ($global:FixtureCalls -cnotcontains "docker inspect --format {{json .NetworkSettings.Ports}} $Id") {
            throw 'Design setup ran before checking the verified container port'
        }
        $Exec=$A -join ' '
        if ($Exec -ceq "exec --user hermes --env HOME=/opt/data --workdir /opt/devkit $Id /opt/hermes/.venv/bin/python /opt/devkit/scripts/design_plugins.py ensure") {
            if ($global:FixtureMode -eq 'disabled') { $global:LASTEXITCODE=20 }
            if ($global:FixtureMode -eq 'install-fail') { $global:LASTEXITCODE=1 }
            return
        }
        $Action=if ($global:FixtureMode -eq 'disabled') {'stop'} else {'start'}
        if ($Exec -ceq "exec --user root $Id /opt/devkit/bin/devkit-review $Action") {
            if ($global:FixtureMode -eq 'start-fail') { $global:LASTEXITCODE=1 }
            return
        }
        throw 'Unexpected Docker exec command or identity in updater'
    }
    throw 'Unexpected Docker command in updater fixture'
}
function Run-Fixture([string]$Mode,[bool]$Fail) {
    $global:FixtureStarted=$false
    $global:FixtureMode=$Mode; $global:FixtureRecreated=$false; $global:FixtureBuildComplete=$false; $global:FixtureCalls.Clear()
    $global:FixtureRunHistory=Join-Path $FixtureHistoryRoot ($Mode+'-'+[Guid]::NewGuid().ToString('N'))
    if ($Mode -like 'history-unavailable*') { [IO.File]::WriteAllText($global:FixtureRunHistory,'owned test blocker') }
    else { [void][IO.Directory]::CreateDirectory($global:FixtureRunHistory) }
    $env:HERMES_DEVKIT_UPDATE_HISTORY_ROOT=$global:FixtureRunHistory
    $global:FixtureCaughtMessage=''
    $Caught=$false
    try {
        & (Join-Path $Root 'update-devkit.ps1') -Container 'fixture-hermes' -Branch 'refactor/devkit-only-runtime' -NoPull -CheckOnly:($Mode -eq 'check') -ForceRebuild:($Mode -eq 'force') -SkipGitHubAuth | Out-Null
    }
    catch { $Caught=$true; $global:FixtureCaughtMessage=$_.Exception.Message; Write-Host "[FIXTURE] $Mode -> $($_.Exception.Message)" }
    if ($Caught -ne $Fail) { throw "Unexpected updater result: $Mode (failed=$Caught)" }
    $Design=@($global:FixtureCalls | Where-Object { $_ -match '^(docker exec |HTTP )' })
    if ($Mode -eq 'install-fail') {
        if ($Design.Count -ne 1 -or $Design[0] -notlike '* ensure' -or
            $global:FixtureCaughtMessage -notlike 'Design operation failed (exit 1)*') {
            throw 'An install failure must stop setup before service control'
        }
    } elseif ($Mode -eq 'start-fail') {
        if ($Design.Count -ne 2 -or $Design[1] -notlike '*/devkit-review start' -or
            $global:FixtureCaughtMessage -notlike 'Cannot start the Mock Review*') {
            throw 'Service control failure was not propagated'
        }
    } elseif ($Fail -or $Mode -eq 'check') {
        if ($Design.Count) { throw "Design setup or HTTP request on a protected path: $Mode" }
    } else {
        $HealthChecks=if ($Mode -eq 'disabled') {0} elseif ($Mode -eq 'health-retry') {3} else {1}
        $Action=if ($Mode -eq 'disabled') {'stop'} else {'start'}
        if ($Design.Count -ne (2 + $HealthChecks) -or $Design[0] -notlike '* ensure' -or
            $Design[1] -notlike "*/devkit-review $Action" -or
            @($Design | Select-Object -Skip 2 | Where-Object { $_ -cne 'HTTP Get http://127.0.0.1:8790/healthz 0 2' }).Count) {
            throw "Unexpected plugin, s6 or health check sequence: $Mode"
        }
    }
    return @($global:FixtureCalls.ToArray())
}
function Read-FixtureEvidence([string]$Phase) {
    $Saved=@(Get-ChildItem -LiteralPath $global:FixtureRunHistory -Filter ($Phase+'.json') -Recurse -File)
    if ($Saved.Count -ne 1) { throw "Expected one retained $Phase snapshot for $global:FixtureMode" }
    $Raw=Get-Content -LiteralPath $Saved[0].FullName -Raw
    if ($Raw -match 'never-store|"Config"|"Env"|"Labels"|"value"') { throw 'History exposed unrelated inspect data or an array wrapper' }
    return ConvertFrom-Json -InputObject $Raw
}
try {
    $Calls=Run-Fixture 'normal' $false
    $Before=Read-FixtureEvidence 'before'
    $After=Read-FixtureEvidence 'after'
    if ($Before.container_id -cne 'fixture-before' -or $After.container_id -cne 'fixture-after' -or
        $Before.image_id -cne $global:FixtureLegacyDigest -or $After.image_id -cne $global:FixtureNewDigest -or
        $Before.mounts -isnot [array] -or $Before.mounts.Count -ne 3 -or $After.mounts.Count -ne 3 -or
        -not $After.comparison.matches) { throw 'Normal updater evidence did not retain the original and recreated identities' }
    $FirstHistory=$global:FixtureRunHistory
    if (@($Calls | Where-Object {$_ -like '* build --pull'}).Count -ne 1) { throw 'Latest was not built exactly once' }
    if (@($Calls | Where-Object {$_ -like 'docker run *'}).Count -ne 1) { throw 'Expected one read-only configuration preflight' }
    if (@($Calls | Where-Object {$_ -like '* up -d --no-build --wait --wait-timeout *'}).Count -ne 1) { throw 'Expected one recreation and readiness wait' }
    if (@($Calls | Where-Object {$_ -like '* image inspect *'}).Count -ne 1) { throw 'Expected one new-image lookup' }
    if (@($Calls | Where-Object {$_ -like '* image inspect *' + $global:FixtureLegacyDigest}).Count) {
        throw 'Obsolete container image was queried despite a usable tagged image'
    }
    if (@($Calls | Where-Object {$_ -eq 'docker inspect fixture-hermes'}).Count -ne 2) { throw 'Unexpected container inspection count' }
    $Calls=Run-Fixture 'first-run' $false
    if (-not $global:FixtureBuildComplete -or -not $global:FixtureRecreated -or
        (Read-FixtureEvidence 'after').comparison.had_previous_mounts -or
        @($Calls | Where-Object { $_ -like 'docker run *' }).Count) { throw 'First installation should start without a migration preflight' }
    [void](Run-Fixture 'disabled' $false)
    [void](Run-Fixture 'install-fail' $true)
    [void](Run-Fixture 'start-fail' $true)
    [void](Run-Fixture 'bad-port' $true)
    if ($global:FixtureCaughtMessage -notlike 'Required mapping: 127.0.0.1:8790:8790*') { throw 'Unsafe board port was not rejected' }
    [void](Run-Fixture 'health-retry' $false)
    Write-Host '[PASS] First install, immutable container ID, design setup, opt-out, failed install, local binding and health retries'
    foreach ($Mode in @('reuse','stopped')) {
        $Calls=Run-Fixture $Mode $false
        if (@($Calls | Where-Object {$_ -like '* build --pull*' -or $_ -like 'docker run *'}).Count -or
            @($Calls | Where-Object {$_ -like '* up -d --no-recreate --no-build --wait *'}).Count -ne 1 -or
            (Read-FixtureEvidence 'after').container_id -ne 'fixture-before') { throw "Existing runtime not reused: $Mode" }
    }
    $Calls=Run-Fixture 'check' $false
    if (@($Calls | Where-Object {$_ -match ' build --pull| up -d|docker run|git merge'}).Count -or
        @(Get-ChildItem $global:FixtureRunHistory).Count) { throw 'Check-only mode changed state' }
    $Calls=Run-Fixture 'env-change' $false
    if ($global:FixtureBuildComplete -or -not $global:FixtureRecreated -or
        @($Calls | Where-Object {$_ -like 'docker run *'}).Count -ne 1) { throw 'Config change needs preflight and Compose up only' }
    foreach ($Mode in @('image-input','tag-missing','force')) {
        $Calls=Run-Fixture $Mode $false
        if (-not $global:FixtureBuildComplete -or -not $global:FixtureRecreated) { throw "Missing build: $Mode" }
    }
    if (-not ($Calls -like '* build --pull --no-cache') -or -not ($Calls -like '* up -d --force-recreate *')) {
        throw 'Force rebuild must refresh the image and replace the container'
    }
    Write-Host '[PASS] Reuse, stopped runtime, check-only, config-only, image change, missing tag and forced rebuild'
    [void](Run-Fixture 'desktop-bind-aliases' $false)
    $Before=Read-FixtureEvidence 'before'
    $After=Read-FixtureEvidence 'after'
    if (-not $After.comparison.matches -or $Before.signature -cne $After.signature -or
        $After.comparison.before_only.Count -ne 0 -or $After.comparison.after_only.Count -ne 0) {
        throw 'Docker Desktop bind aliases produced a mount difference'
    }
    foreach ($Bind in $global:FixtureDevKitBinds) {
        $Old=@($Before.mounts | Where-Object { $_.Destination -ceq $Bind.Destination })
        $New=@($After.mounts | Where-Object { $_.Destination -ceq $Bind.Destination })
        if ($Old.Count -ne 1 -or $New.Count -ne 1 -or
            $Old[0].Source -cne $Bind.Before -or $New[0].Source -cne $Bind.After -or
            $Old[0].RW -or $New[0].RW) { throw "Lost original read-only bind evidence for $($Bind.Destination)" }
    }
    [void](Run-Fixture 'boot-fail' $true)
    if (@(Get-ChildItem -LiteralPath $FirstHistory -Filter '*.json' -Recurse -File).Count -ne 2) { throw 'Another updater run removed previous history' }
    foreach ($Mode in @('legacy-config','build-fail','dirty','image-missing-after-build')) {
        $Calls=Run-Fixture $Mode $true
        if (@($Calls | Where-Object {$_ -like 'docker stop *' -or $_ -like '* up -d *'}).Count) { throw "Current runtime changed after $Mode" }
        if ($Mode -ne 'dirty') { [void](Read-FixtureEvidence 'before') }
        if (@(Get-ChildItem -LiteralPath $global:FixtureRunHistory -Filter 'after.json' -Recurse -File).Count) {
            throw "After snapshot was invented before recreation after $Mode"
        }
    }
    $Calls=Run-Fixture 'mount-mismatch' $true
    if (@($Calls | Where-Object {$_ -like '* up -d *'}).Count -ne 1) { throw 'Mount mismatch triggered unsafe automatic repair' }
    $Before=Read-FixtureEvidence 'before'
    $After=Read-FixtureEvidence 'after'
    if ($Before.mounts[0].Name -cne 'keep-me' -or $After.mounts[0].Name -cne 'wrong-volume' -or
        $After.comparison.matches -or $After.comparison.before_only.Count -ne 1 -or $After.comparison.after_only.Count -ne 1 -or
        $global:FixtureCaughtMessage -notlike 'Mount identity changed after recreation.*') {
        throw 'Mismatch history or original failure was lost'
    }
    [void](Run-Fixture 'mount-case-mismatch' $true)
    $After=Read-FixtureEvidence 'after'
    if ($After.comparison.matches -or
        $After.comparison.before_only -cnotcontains 'bind|D:/workspace|/workspace|True|rprivate' -or
        $After.comparison.after_only -cnotcontains 'bind|D:/Workspace|/workspace|True|rprivate' -or
        $global:FixtureCaughtMessage -notlike 'Mount identity changed after recreation.*') {
        throw 'Updater did not report a directory case change across bind source formats'
    }
    [void](Run-Fixture 'history-unavailable' $false)
    [void](Run-Fixture 'history-unavailable-mismatch' $true)
    if ($global:FixtureCaughtMessage -notlike 'Mount identity changed after recreation.*') { throw 'History failure hid the original mount error' }
    Write-Host '[PASS] One read-only plan, one build/recreation; boot, mount, dirty checkout and legacy config guards'
    Write-Host '[PASS] Before/after mount history survives success and failure without changing updater decisions or exposing credentials'
}
finally {
    Remove-Item Function:\git -ErrorAction SilentlyContinue
    Remove-Item Function:\docker -ErrorAction SilentlyContinue
    Remove-Item Function:\Assert-FixtureBeforeEvidence -ErrorAction SilentlyContinue
    $env:LOCALAPPDATA=$OriginalLocal
    $env:DOCKER_CONTEXT=$OriginalContext
    if ($OriginalHistoryExists) { $env:HERMES_DEVKIT_UPDATE_HISTORY_ROOT=$OriginalHistory }
    else { Remove-Item Env:HERMES_DEVKIT_UPDATE_HISTORY_ROOT -ErrorAction SilentlyContinue }
    if (Test-Path -LiteralPath $FixtureHistoryRoot) { Remove-Item -LiteralPath $FixtureHistoryRoot -Recurse -Force }
}

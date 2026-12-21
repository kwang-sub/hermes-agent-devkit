#requires -Version 5.1
# No Docker daemon, real task registration, live prompts or user's session files.
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$marker = [string][char]0xAC00
$fixture = Join-Path ([IO.Path]::GetTempPath()) ("devkit $marker & metrics " + [Guid]::NewGuid().ToString('N'))
$folder = Join-Path $fixture 'metrics'
$entry = Join-Path $fixture 'tools/metrics/measure-devkit.ps1'
$latest = Join-Path $folder 'latest.json'
$history = Join-Path $folder 'history.csv'
$metricFixture = @{}
$metricFixture.task = $null
$metricFixture.mode = 'ok'
$metricFixture.calls = [Collections.Generic.List[string]]::new()
$metricFixture.source = ''
$utf8 = [Text.UTF8Encoding]::new($false)

function Assert-Result($Success, $Description) {
    if (-not $Success) { throw "Assertion failed: $Description" }
}

function docker {
    $metricFixture.calls.Add(($args -join ' '))
    $global:LASTEXITCODE = 0
    if ($args[0] -eq 'container' -and $args[1] -eq 'inspect') {
        if ($metricFixture.mode -eq 'stopped') { return 'false' }
        return 'true'
    }
    if ($args[0] -ne 'exec') { throw 'Unexpected Docker operation.' }
    $metricFixture.source = $input -join "`n"
    if ($metricFixture.mode -eq 'bad-json') { return 'private-information!' }
    if ($metricFixture.mode -eq 'failed') { $global:LASTEXITCODE = 42; return 'private-information!' }
    $bench = if ($args -contains '--benchmark') { @{runs = 2} } else { $null }
    return ConvertTo-Json -Compress -Depth 8 -InputObject @{
        metrics = @{status = $metricFixture.mode; size = 123}
        summary = '\uAC00'
        comparison = 'compared'
        history_header = 'size,status'
        history_row = "123,$($metricFixture.mode)"
        benchmark = $bench
    } | ForEach-Object { $_.Replace('\\uAC00','\uAC00') }
}

function Get-ScheduledTask { param($TaskPath, $TaskName, $ErrorAction) return $metricFixture.task }
function New-ScheduledTaskAction {
    param($Execute, $Argument, $WorkingDirectory)
    return @{Execute=$Execute; Arguments=$Argument; WorkingDirectory=$WorkingDirectory}
}
function New-ScheduledTaskTrigger {
    param([switch]$Weekly, $DaysOfWeek, [datetime]$At)
    Assert-Result ($Weekly -and $DaysOfWeek -eq 'Monday' -and $At.Hour -eq 9) 'weekly trigger'
}
function New-ScheduledTaskSettingsSet {
    param([switch]$StartWhenAvailable, $MultipleInstances)
    Assert-Result ($StartWhenAvailable -and $MultipleInstances -eq 'IgnoreNew') 'scheduler overlap guard'
}
function Register-ScheduledTask {
    param($TaskName, $TaskPath, $Action, $Settings, $Trigger, [switch]$Force)
    $metricFixture.task = @{Actions=@($Action); State='Ready'}
}
function Unregister-ScheduledTask {
    param($TaskName, $TaskPath, [switch]$Confirm)
    $metricFixture.task = $null
}

try {
    [void][IO.Directory]::CreateDirectory((Join-Path $fixture 'tools/metrics'))
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'measure-devkit.ps1') -Destination $entry
    [IO.File]::WriteAllText((Join-Path $fixture 'tools/metrics/collect_metrics.py'), "# $marker", $utf8)
    & $entry -InstallSchedule | Out-Null
    $arguments = $metricFixture.task.Actions[0].Arguments
    Assert-Result ($arguments.Contains('"' + $entry + '"') -and $arguments.EndsWith('-Days 7 -ContainerName hermes-dev')) 'quoted checkout path'
    Assert-Result (($arguments -notmatch 'Benchmark') -and ((& $entry -ScheduleStatus) -match 'Ready')) 'schedule is offline'
    & $entry -InstallSchedule -Days 14 -ContainerName custom-dev | Out-Null
    Assert-Result ($metricFixture.task.Actions[0].Arguments.EndsWith('-Days 14 -ContainerName custom-dev')) 'update own schedule'
    $metricFixture.task.Actions[0].Arguments = '-File "another-checkout.ps1"'
    foreach ($operation in @(@{InstallSchedule=$true}, @{RemoveSchedule=$true})) {
        $errorMessage = ''
        try { & $entry @operation | Out-Null } catch { $errorMessage = $_.Exception.Message }
        Assert-Result ($errorMessage -like 'Refusing*') 'guard task name collisions'
    }
    $metricFixture.task.Actions[0].Arguments = $arguments
    & $entry -RemoveSchedule | Out-Null
    Assert-Result ((& $entry -ScheduleStatus) -match 'NotInstalled') 'schedule removed'
    foreach ($invalid in @(@{Benchmark=$true; InstallSchedule=$true}, @{Skill='dev-db-query'},
                           @{ContainerName='invalid -entry'}, @{ContainerName="dev`n"}, @{Days=0})) {
        $rejected = $false
        try { & $entry @invalid | Out-Null } catch { $rejected = $true }
        Assert-Result $rejected 'reject invalid arguments before measurement or registration'
    }
    Assert-Result ($null -eq $metricFixture.task -and $metricFixture.calls.Count -eq 0 -and -not (Test-Path $folder)) 'schedule isolated from collection'

    & $entry | Out-Null
    Assert-Result ($metricFixture.calls[1] -eq 'exec -i --user hermes hermes-dev /opt/hermes/.venv/bin/python -I -B - --days 7') 'default command'
    Assert-Result ($metricFixture.source.Contains('PREVIOUS_B64 = ""') -and $metricFixture.source.Contains($marker)) 'source with unicode'
    $old = [Convert]::ToBase64String([IO.File]::ReadAllBytes($latest))
    $summary = Get-ChildItem -LiteralPath $folder -Filter 'summary.md' -Recurse -File
    Assert-Result ([IO.File]::ReadAllText($summary.FullName) -eq $marker) 'UTF-8 report'
    Assert-Result ([IO.File]::ReadAllBytes($summary.FullName).Length -eq 3) 'no BOM before Korean text'
    Assert-Result (@(Get-ChildItem $folder -Filter 'benchmark.json' -Recurse).Count -eq 0) 'no default benchmark'

    & $entry -ContainerName custom-dev -Days 14 -Benchmark -Repeat 2 -Skill dev-db-query | Out-Null
    Assert-Result ($metricFixture.calls[3] -match 'custom-dev .+ --days 14 --benchmark --skill dev-db-query --repeat 2$') 'benchmark args'
    Assert-Result ($metricFixture.source.Contains($old)) 'previous data for comparison'
    Assert-Result (@(Get-ChildItem $folder -Filter 'benchmark.json' -Recurse).Count -eq 1) 'benchmark stored'

    $metricFixture.mode = 'partial'
    & $entry | Out-Null
    Assert-Result ([IO.File]::ReadAllLines($history).Count -eq 4) 'one header and three samples'
    Assert-Result ([IO.File]::ReadAllLines($history)[-1] -eq '123,partial') 'partial row is marked'
    Assert-Result (@(Get-ChildItem $folder -Filter 'metrics.json' -Recurse).Count -eq 3) 'no same-day overwrite'

    $guard = [IO.File]::Open((Join-Path $folder '.collect.lock'), 'Open', 'ReadWrite', 'None')
    try {
        $errorMessage = ''
        try { & $entry | Out-Null } catch { $errorMessage = $_.Exception.Message }
        Assert-Result ($errorMessage -like '*busy*' -and $metricFixture.calls.Count -eq 6) 'no overlapping collection'
    } finally {
        $guard.Dispose()
    }

    foreach ($state in 'stopped', 'bad-json', 'failed') {
        $metricFixture.mode = $state
        $errorMessage = ''
        try { & $entry | Out-Null } catch { $errorMessage = $_.Exception.Message }
        Assert-Result ($errorMessage -match 'Metrics unavailable' -and $errorMessage -notmatch 'private-information') "safe failure ($state)"
        if ($state -eq 'stopped') { Assert-Result ($metricFixture.calls[-1] -like 'container inspect *') 'do not exec on stopped container' }
    }
    Assert-Result (@(Get-ChildItem $folder -Filter 'status.json' -Recurse).Count -eq 3) 'failure metadata'
    Assert-Result ([Convert]::ToBase64String([IO.File]::ReadAllBytes($latest)) -eq $old) 'last good result preserved'
    Assert-Result ([IO.File]::ReadAllLines($history).Count -eq 4) 'no fake history entries'
    Write-Output 'PASS: DevKit metrics, reports and scheduling fixtures'
} finally {
    if (Test-Path -LiteralPath $fixture) { Remove-Item -LiteralPath $fixture -Recurse -Force }
}

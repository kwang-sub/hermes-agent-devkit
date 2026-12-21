#requires -Version 5.1
# Run the read-only collector in the running DevKit container. A live model is opt-in.
[CmdletBinding(DefaultParameterSetName = 'Measure')]
param(
    [Parameter(ParameterSetName = 'Measure')]
    [Parameter(ParameterSetName = 'Install')]
    [ValidateRange(1, 365)]
    [int]$Days = 7,

    [Parameter(ParameterSetName = 'Measure')]
    [Parameter(ParameterSetName = 'Install')]
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_.-]*\z')]
    [string]$ContainerName = 'hermes-dev',

    [Parameter(ParameterSetName = 'Measure')]
    [switch]$Benchmark,
    [Parameter(ParameterSetName = 'Measure')]
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_.-]*\z')]
    [string]$Skill = 'dev-project-pattern',
    [Parameter(ParameterSetName = 'Measure')]
    [ValidateRange(1, 20)]
    [int]$Repeat = 5,

    [Parameter(Mandatory, ParameterSetName = 'Install')]
    [switch]$InstallSchedule,
    [Parameter(Mandatory, ParameterSetName = 'Status')]
    [switch]$ScheduleStatus,
    [Parameter(Mandatory, ParameterSetName = 'Remove')]
    [switch]$RemoveSchedule
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

function Set-DevKitMetricsSchedule {
    $taskName = 'HermesDevKit-Metrics'
    $program = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    $prefix = '-NoLogo -NoProfile -NonInteractive -File "' + $PSCommandPath + '" '
    $task = Get-ScheduledTask -TaskPath '\' -TaskName $taskName -ErrorAction SilentlyContinue
    $ownedArgs = '^' + [regex]::Escape($prefix) + '-Days [0-9]+ -ContainerName [A-Za-z0-9][A-Za-z0-9_.-]*\z'
    if ($task -and (@($task.Actions).Count -ne 1 -or $task.Actions[0].Execute -ne $program -or
        $task.Actions[0].Arguments -notmatch $ownedArgs)) {
        throw "Refusing to modify a schedule owned by another script or checkout."
    }
    if ($ScheduleStatus) {
        $state = if ($task) { [string]$task.State } else { 'NotInstalled' }
        Write-Output "$taskName $state"
        return
    }
    if ($RemoveSchedule) {
        if ($task) { Unregister-ScheduledTask -TaskName $taskName -TaskPath '\' -Confirm:$false }
        Write-Output "$taskName is not installed."
        return
    }
    if (-not $InstallSchedule) { throw 'Choose an explicit schedule action.' }
    $action = New-ScheduledTaskAction -Execute $program -WorkingDirectory $PSScriptRoot `
        -Argument ($prefix + "-Days $Days -ContainerName $ContainerName")
    $trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At ([DateTime]::Today.AddHours(9))
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew
    Register-ScheduledTask -TaskName $taskName -TaskPath '\' -Action $action -Settings $settings `
        -Trigger $trigger -Force:([bool]$task) | Out-Null
    Write-Output "Installed $taskName for Monday 09:00 local time."
}

if ($PSCmdlet.ParameterSetName -ne 'Measure') {
    Set-DevKitMetricsSchedule
    return
}
if (-not $Benchmark -and ($PSBoundParameters.ContainsKey('Skill') -or $PSBoundParameters.ContainsKey('Repeat'))) {
    throw 'Specify -Benchmark to use -Skill or -Repeat.'
}

$utf8 = [Text.UTF8Encoding]::new($false)
$devkitRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$metricsRoot = Join-Path $devkitRoot 'metrics'
$latest = Join-Path $metricsRoot 'latest.json'
$history = Join-Path $metricsRoot 'history.csv'

function Assert-MetricsPath([string]$Path) {
    if ((Test-Path -LiteralPath $Path) -and
        ([IO.File]::GetAttributes($Path) -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Metrics output must not be redirected by a symbolic link or junction.'
    }
}

function Invoke-MetricsCollector {
    # UTF-8 without BOM for Windows PowerShell. The JSON envelope uses ASCII escapes.
    $OutputEncoding = $utf8
    $previous = ''
    if ([IO.File]::Exists($latest)) {
        $previous = [Convert]::ToBase64String([IO.File]::ReadAllBytes($latest))
    }
    $source = 'PREVIOUS_B64 = "' + $previous + '"' + "`n" +
        [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'collect_metrics.py'), $utf8)
    $arguments = @('exec', '-i', '--user', 'hermes', $ContainerName,
        '/opt/hermes/.venv/bin/python', '-I', '-B', '-', '--days', "$Days")
    if ($Benchmark) { $arguments += @('--benchmark', '--skill', $Skill, '--repeat', "$Repeat") }
    $raw = $source | docker @arguments 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'Collection failed.' }
    $options = @{}
    if ($PSVersionTable.PSVersion -ge [version]'7.5') { $options['DateKind'] = 'String' }
    $report = ConvertFrom-Json -InputObject ($raw -join "`n") @options
    if ($report.metrics.status -notin @('ok', 'partial') -or -not $report.summary -or
        -not $report.comparison -or -not $report.history_header -or -not $report.history_row) {
        throw 'Invalid metrics envelope.'
    }
    return $report
}

function Save-MetricsReport($Report, [string]$Directory) {
    $json = ConvertTo-Json -InputObject $Report.metrics -Depth 50
    [IO.File]::WriteAllText((Join-Path $Directory 'metrics.json'), $json, $utf8)
    [IO.File]::WriteAllText((Join-Path $Directory 'summary.md'), $Report.summary, $utf8)
    [IO.File]::WriteAllText((Join-Path $Directory 'comparison.md'), $Report.comparison, $utf8)
    if ($null -ne $Report.benchmark) {
        $bench = ConvertTo-Json -InputObject $Report.benchmark -Depth 50
        [IO.File]::WriteAllText((Join-Path $Directory 'benchmark.json'), $bench, $utf8)
    }
    $row = $Report.history_row.TrimEnd() + "`r`n"
    if (-not [IO.File]::Exists($history) -or (Get-Item -LiteralPath $history).Length -eq 0) {
        $row = $Report.history_header.TrimEnd() + "`r`n" + $row
    }
    [IO.File]::AppendAllText($history, $row, $utf8)
    if ($Report.metrics.status -eq 'ok') {
        $temp = Join-Path $Directory 'latest.tmp'
        [IO.File]::WriteAllText($temp, $json, $utf8)
        if ([IO.File]::Exists($latest)) {
            [IO.File]::Replace($temp, $latest, [System.Management.Automation.Language.NullString]::Value)
        } else {
            [IO.File]::Move($temp, $latest)
        }
    }
}

$now = Get-Date
$day = Join-Path $metricsRoot $now.ToString('yyyy-MM-dd')
$run = Join-Path $day ($now.ToString('HHmmss') + '-' + [Guid]::NewGuid().ToString('N').Substring(0, 8))
$lockPath = Join-Path $metricsRoot '.collect.lock'
foreach ($target in @($metricsRoot, $day, $run, $lockPath, $latest, $history)) { Assert-MetricsPath $target }
[void][IO.Directory]::CreateDirectory($metricsRoot)
try {
    $lock = [IO.File]::Open($lockPath, 'OpenOrCreate', 'ReadWrite', 'None')
} catch {
    throw 'Metrics directory is busy or not writable.'
}
try {
    [void][IO.Directory]::CreateDirectory($run)
    $stage = 'container_unavailable'
    $running = docker container inspect --format '{{.State.Running}}' $ContainerName 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'Docker or container unavailable.' }
    if ($running -ne 'true') {
        $stage = 'container_stopped'
        throw 'Container is stopped.'
    }
    $stage = 'collection_failed'
    $report = Invoke-MetricsCollector
    $stage = 'save_failed'
    Save-MetricsReport $report $run
    Write-Output "Metrics $($report.metrics.status): $run"
} catch {
    # Never print the raw provider, Docker, or JSON parser error.
    $failure = @{status = 'skipped'; reason = $stage; timestamp = $now.ToString('o')} | ConvertTo-Json
    [IO.File]::WriteAllText((Join-Path $run 'status.json'), $failure, $utf8)
    throw "Metrics unavailable ($stage). See $run/status.json."
} finally {
    $lock.Dispose()
}

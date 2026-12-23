#requires -Version 5.1

<# Update DevKit without replacing user data, local edits, or mounts.
   Build before recreation; use native Compose readiness. Legacy migration is manual. #>

param(
    [string]$Branch = "dev",
    [string]$Remote = "origin",
    [string]$Container = "hermes-dev",
    [switch]$NoPull,
    [switch]$CheckOnly,
    [switch]$ForceRebuild,
    # Old callers may pass these flags; none bypasses mount protection.
    [switch]$NoRepair,
    [switch]$SkipVerify,
    [switch]$VerifyDetailed,
    [switch]$ConfigureGitHub,
    [switch]$SkipProfileInit,
    [switch]$SkipGitHubAuth
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = "Stop"

function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)]
        [string]$FilePath,
        [string[]]$Arguments = @()
    )

    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed. ExitCode=$LASTEXITCODE Command=$FilePath $($Arguments -join ' ')"
    }
}

function Invoke-NativeCapture {
    param(
        [Parameter(Mandatory = $true)]
        [string]$FilePath,
        [string[]]$Arguments = @()
    )

    $Output = & $FilePath @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
        # Resolved Compose config may contain credentials; never expose its capture.
        $Detail = if ($FilePath -eq "docker" -and $Arguments -contains "config") {
            "Compose configuration failed; check local .env and compose.yml."
        } else { (@($Output) -join [Environment]::NewLine).Trim() }
        throw "Command failed. ExitCode=$LASTEXITCODE Command=$FilePath $($Arguments -join ' ')`n$Detail"
    }
    return @($Output)
}

function Get-CapturedText {
    param(
        [AllowNull()]
        [object]$Output
    )

    if ($null -eq $Output) {
        return ""
    }

    return ((@($Output) | ForEach-Object { [string]$_ }) -join [Environment]::NewLine).Trim()
}

function Restart-UpdatedUpdater {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ScriptPath,
        [Parameter(Mandatory = $true)]
        [string]$BranchName,
        [Parameter(Mandatory = $true)]
        [string]$RemoteName,
        [Parameter(Mandatory = $true)]
        [string]$ContainerName,
        [switch]$ForceRebuildRequested
    )

    $PowerShellExecutable = if ($PSVersionTable.PSEdition -eq "Core") {
        Join-Path $PSHOME "pwsh.exe"
    }
    else {
        Join-Path $PSHOME "powershell.exe"
    }

    if (-not (Test-Path -LiteralPath $PowerShellExecutable -PathType Leaf)) {
        throw "Current PowerShell executable was not found for updater restart: $PowerShellExecutable"
    }

    $RestartArgs = @(
        "-NoLogo",
        "-NoProfile",
        "-ExecutionPolicy", "Bypass",
        "-File", $ScriptPath,
        "-Branch", $BranchName,
        "-Remote", $RemoteName,
        "-Container", $ContainerName,
        "-NoPull"
    )
    if ($ForceRebuildRequested) { $RestartArgs += "-ForceRebuild" }
    Write-Host "[RESTART] update-devkit.ps1 changed during fast-forward. Re-executing the updated script with -NoPull."
    & $PowerShellExecutable @RestartArgs
    $RestartExitCode = $LASTEXITCODE
    if ($RestartExitCode -ne 0) {
        throw "Updated updater failed. ExitCode=$RestartExitCode"
    }
}

function Get-HermesWindowsTempContainerPath {
    $LocalAppData = [Environment]::GetEnvironmentVariable("LOCALAPPDATA", "Process")
    if ([string]::IsNullOrWhiteSpace($LocalAppData)) {
        throw "LOCALAPPDATA is not defined. Cannot derive the Windows Temp mount path."
    }

    $Normalized = $LocalAppData.TrimEnd('\', '/')
    if ($Normalized -notmatch '^([A-Za-z]):[\\/](.+)$') {
        throw "Unsupported LOCALAPPDATA path: $LocalAppData"
    }

    $Drive = $Matches[1].ToLowerInvariant()
    $Tail = ($Matches[2] -replace '\\', '/').Trim('/')
    return "/mnt/$Drive/$Tail/Temp"
}

function Read-ContainerInspect {
    param([string]$Name, [switch]$AllowMissing)
    $Prior = $ErrorActionPreference
    try {
        $ErrorActionPreference = "SilentlyContinue"
        $Raw = & docker inspect $Name 2>$null
        $Code = $LASTEXITCODE
    }
    finally { $ErrorActionPreference = $Prior }
    if ($Code -ne 0) {
        if ($AllowMissing) {
            # A daemon failure is not proof of an absent container.
            # Only an inspect object or null may reach the caller on first install.
            Invoke-Native -FilePath "docker" -Arguments @("info", "--format", "{{.ServerVersion}}") | Out-Null
            $Names = Get-CapturedText -Output (Invoke-NativeCapture -FilePath "docker" -Arguments @("container", "ls", "-a", "--format", "{{.Names}}"))
            if (@($Names -split "`n") -contains $Name) { throw "Existing container inspection failed" }
            return $null
        }
        throw "Container inspection failed: $Name"
    }
    $Result = @(ConvertFrom-Json -InputObject (Get-CapturedText -Output $Raw))
    if ($Result.Count -ne 1) { throw "Expected exactly one container inspection result" }
    return $Result[0]
}

function Resolve-LocalImageId {
    param([Parameter(Mandatory=$true)][string]$Reference)
    if ([string]::IsNullOrWhiteSpace($Reference)) { throw "Docker image reference is empty" }
    # docker inspect <container>.Image can become unresolvable after a tagged build.
    # Always resolve and pin the image actually used by each read-only check.
    $PreviousPreference=$ErrorActionPreference
    try {
        $ErrorActionPreference="SilentlyContinue"
        $Raw=& docker image inspect --format "{{.Id}}" $Reference 2>$null
        $Code=$LASTEXITCODE
    }
    finally { $ErrorActionPreference=$PreviousPreference }
    if ($Code -ne 0) { return $null }
    $Digest=Get-CapturedText -Output $Raw
    if ($Digest -notmatch "^sha256:[0-9a-fA-F]{64}$") {
        throw "Docker image lookup returned an invalid identity for $Reference"
    }
    return $Digest
}

function Get-BuildKey {
    param([string]$Revision, [object]$Build)
    # Compare against the deployed image, not the last pull (also covers -NoPull and retries).
    # Include the pack and skill helper copied into the image. Keep in sync with Dockerfile.
    $Paths = @('Dockerfile','.dockerignore','docker','plugins','scripts','custom-skills/_lib/process_execution.py','shared/design-plugins')
    $Tree = @(Invoke-NativeCapture -FilePath git -Arguments (@('ls-tree','-r',$Revision,'--') + $Paths) |
        Where-Object { $_ -cnotmatch '\tscripts/(test_[^/]+\.py|[^/]+\.ps1)$' })
    if (-not $Tree.Count) { throw 'No tracked Docker inputs found' }
    $Inputs = ($Tree -join "`n") + "`n" + ($Build | ConvertTo-Json -Depth 30 -Compress)
    $Hasher = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($Hasher.ComputeHash([Text.Encoding]::UTF8.GetBytes($Inputs))).Replace('-','').ToLowerInvariant() }
    finally { $Hasher.Dispose() }
}

function Get-ContainerLabel {
    param([object]$Inspect, [string]$Key)
    if ($null -eq $Inspect -or $null -eq $Inspect.Config.Labels) { return '' }
    $Property = $Inspect.Config.Labels.PSObject.Properties[$Key]
    if ($null -ne $Property) { return [string]$Property.Value }
    return ''
}

function Assert-PostUpdate {
    param([object[]]$BeforeMounts, [string]$Name, [string]$MountEvidenceDirectory)
    $After = Read-ContainerInspect -Name $Name
    Write-MountEvidence -Directory $MountEvidenceDirectory -Phase after -Inspect $After -ContainerName $Name -BeforeMounts $BeforeMounts
    if ($BeforeMounts.Count -gt 0 -and (Get-MountSignature $BeforeMounts) -cne (Get-MountSignature @($After.Mounts))) {
        throw "Mount identity changed after recreation. Do not use the container; review the mount evidence."
    }
    if (-not $After.State.Running) { throw "Container is not running; inspect Docker logs." }
    # The ID pins the subsequent port check and both exec calls to this verified container.
    & (Join-Path $RepoRoot 'scripts/design-plugins.ps1') -Mode ensure -Container $After.Id
    if ($LASTEXITCODE -ne 0) { throw "Design plugin setup failed. The existing DevKit data was kept." }
}

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$OriginalLocation = Get-Location
$PreviousWindowsTempPathExists = Test-Path Env:HERMES_WINDOWS_TEMP_CONTAINER_PATH
$PreviousWindowsTempPath = if ($PreviousWindowsTempPathExists) { $env:HERMES_WINDOWS_TEMP_CONTAINER_PATH } else { $null }
$OverrideFile = $null
try {
    Set-Location $RepoRoot
    if ($SkipProfileInit) { throw "DevKit skill registration cannot be bypassed." }
    if ($VerifyDetailed -or $ConfigureGitHub) {
        Write-Warning "Detailed runtime verification and GitHub login are no longer update operations. Use the relevant tool directly."
    }
    foreach ($Command in @("git","docker")) {
        if (-not (Get-Command $Command -ErrorAction SilentlyContinue)) { throw "Missing required command: $Command" }
    }
    Invoke-Native -FilePath "docker" -Arguments @("info", "--format", "{{.ServerVersion}}")
    $GitRoot=Get-CapturedText -Output (Invoke-NativeCapture -FilePath "git" -Arguments @("rev-parse","--show-toplevel"))
    if ([IO.Path]::GetFullPath($GitRoot).TrimEnd('\','/') -ne [IO.Path]::GetFullPath($RepoRoot).TrimEnd('\','/')) {
        throw "Updater must run in its own DevKit checkout"
    }
    $Dirty=Get-CapturedText -Output (Invoke-NativeCapture -FilePath "git" -Arguments @("status", "--porcelain=v1", "--untracked-files=normal"))
    if ($Dirty) { throw "DevKit has local changes; preserve/reconcile them before updating." }
    $Current=Get-CapturedText -Output (Invoke-NativeCapture -FilePath "git" -Arguments @("branch","--show-current"))
    if ($Current -cne $Branch) { throw "Expected branch $Branch; current=$Current" }
    $BeforeSha=Get-CapturedText -Output (Invoke-NativeCapture -FilePath "git" -Arguments @("rev-parse","HEAD"))
    $AfterSha=$BeforeSha
    if (-not $NoPull) {
        Invoke-Native -FilePath "git" -Arguments @("fetch", "--prune", $Remote)
        $RemoteRef="$Remote/$Branch"
        $Counts=(Get-CapturedText -Output (Invoke-NativeCapture -FilePath "git" -Arguments @("rev-list","--left-right","--count","HEAD...$RemoteRef"))) -split '\s+'
        if ($Counts.Count -ne 2 -or [int]$Counts[0] -gt 0) { throw "Local commits/divergence detected; refusing merge or rebase" }
        if ($CheckOnly) {
            $AfterSha=Get-CapturedText -Output (Invoke-NativeCapture -FilePath git -Arguments @("rev-parse",$RemoteRef))
        } else {
            Invoke-Native -FilePath "git" -Arguments @("merge", "--ff-only", $RemoteRef)
            $AfterSha=Get-CapturedText -Output (Invoke-NativeCapture -FilePath git -Arguments @("rev-parse","HEAD"))
        }
    }
    $ChangedFiles=@()
    if ($BeforeSha -ne $AfterSha) {
        $ChangedFiles=@(Invoke-NativeCapture -FilePath "git" -Arguments @("diff","--name-only",$BeforeSha,$AfterSha))
    }
    if ($CheckOnly) {
        Write-Host "[CHECK] $BeforeSha -> $AfterSha ($($ChangedFiles.Count) changed paths)"
        if ($ChangedFiles -contains 'compose.yml' -or $ChangedFiles -contains 'update-devkit.ps1' -or $ChangedFiles -contains 'scripts/devkit-mounts.ps1') {
            Write-Host "[CHECK] Re-evaluate after pull: updater or Compose definition changed; recreation possible."
            return
        }
    }
    if (-not $NoPull -and $ChangedFiles -contains "update-devkit.ps1") {
        Restart-UpdatedUpdater -ScriptPath $MyInvocation.MyCommand.Path -BranchName $Branch -RemoteName $Remote -ContainerName $Container -ForceRebuildRequested:$ForceRebuild
        return
    }
    if ($ChangedFiles -contains "sample.env") { Write-Warning "sample.env changed. Existing .env is intentionally not overwritten." }
    . (Join-Path $RepoRoot "scripts/devkit-mounts.ps1")
    $env:HERMES_WINDOWS_TEMP_CONTAINER_PATH=Get-HermesWindowsTempContainerPath
    $ComposeArgs=@("compose","--project-directory",$RepoRoot,"-f",(Join-Path $RepoRoot "compose.yml"))
    # Never print resolved compose configuration: it contains user credentials.
    $ModelRaw=Get-CapturedText -Output (Invoke-NativeCapture -FilePath "docker" -Arguments ($ComposeArgs+@("config","--format","json")))
    $Model=ConvertFrom-Json -InputObject $ModelRaw
    if ($Model.services.hermes.container_name -cne $Container) { throw "Container selection differs from .env/Compose; reconcile before updating" }
    $SkillsRoot=[string]$Model.services.hermes.environment.HERMES_CONTAINER_CUSTOM_SKILLS_PATH
    $Existing=Read-ContainerInspect -Name $Container -AllowMissing
    $ImageName=[string]$Model.services.hermes.image
    if ([string]::IsNullOrWhiteSpace($ImageName)) { throw "Compose Hermes image name is missing" }
    $BeforeMounts=@()
    $Key=Get-BuildKey -Revision $AfterSha -Build $Model.services.hermes.build
    $KeyLabel='io.hermes-devkit.build-inputs'
    $Override=@{services=@{hermes=@{}}}
    if ($null -ne $Existing) {
        $BeforeMounts=@($Existing.Mounts)
        $Override=New-PreservedMountOverride -Mounts $BeforeMounts -Workspace ([string]$Existing.Config.WorkingDir) -ComposeModel $Model
    }
    # Stamp the image via Compose. No local state file and no resolved credentials in the override.
    $Override.services.hermes.build=@{labels=@{$KeyLabel=$Key}}
    $OverrideFile=[IO.Path]::GetTempFileName()
    [IO.File]::WriteAllText($OverrideFile,($Override | ConvertTo-Json -Depth 30),(New-Object Text.UTF8Encoding($false)))
    $ComposeArgs+=@("-f",$OverrideFile)

    $NeedsBuild=$ForceRebuild -or (Get-ContainerLabel $Existing $KeyLabel) -cne $Key
    $BuiltImage=$null
    if (-not $NeedsBuild) {
        $BuiltImage=Resolve-LocalImageId -Reference $ImageName
        $NeedsBuild= -not $BuiltImage -or $BuiltImage -cne $Existing.Image
    }
    $SameConfig=$false
    if ($null -ne $Existing) {
        $HashLine=Get-CapturedText -Output (Invoke-NativeCapture -FilePath docker -Arguments ($ComposeArgs+@('config','--hash=hermes')))
        if ($HashLine -notmatch '^hermes\s+([0-9a-fA-F]{64})$') { throw 'Could not read the Compose service hash' }
        $SameConfig=(Get-ContainerLabel $Existing 'com.docker.compose.config-hash') -ceq $Matches[1]
    }
    if ($CheckOnly) {
        $Action=if ($null -eq $Existing) { 'create' }
            elseif ($ForceRebuild) { 'force-recreate' }
            elseif (-not $SameConfig) { 'configuration changed; recreate' }
            elseif ($NeedsBuild) { 'recreate if image changes' }
            elseif ($Existing.State.Running) { 'reuse' } else { 'start existing' }
        Write-Host "[CHECK] Build=$NeedsBuild; container=$Action"
        return
    }
    $MountEvidenceDirectory=New-MountEvidenceDirectory
    Write-MountEvidence -Directory $MountEvidenceDirectory -Phase before -Inspect $Existing -ContainerName $Container
    if ($NeedsBuild) {
        Write-Host "[RUN] Build latest Hermes; existing runtime remains until success"
        $BuildArgs = $ComposeArgs + @("build","--pull")
        if ($ForceRebuild) { $BuildArgs += "--no-cache" }
        Invoke-Native -FilePath "docker" -Arguments $BuildArgs
        $BuiltImage=Resolve-LocalImageId -Reference $ImageName
        if (-not $BuiltImage) { throw "Newly built Hermes image is not available; existing container was not stopped." }
    } else { Write-Host "[SKIP] Image inputs and local image unchanged" }

    $Reuse=$SameConfig -and -not $ForceRebuild -and $Existing.Image -ceq $BuiltImage
    if ($null -ne $Existing -and -not $Reuse) {
        # One lightweight read-only preflight: refuse an unfinished legacy migration
        # before replacing the container. No Kanban scan or automatic archive.
        & (Join-Path $RepoRoot "scripts/init-devkit.ps1") -Container $Container -Mode configure-plan -SkillsRoot $SkillsRoot -ImageReference $BuiltImage
        if ($LASTEXITCODE -ne 0) { throw "Default configuration preflight failed; existing container was not recreated." }
    }
    $UpArgs=$ComposeArgs+@("up","-d")
    if ($ForceRebuild) { $UpArgs+="--force-recreate" }
    elseif ($Reuse) {
        Write-Host "[REUSE] Keep existing container $Container"
        $UpArgs+="--no-recreate"
    } else { Write-Host "[RUN] Apply image or configuration changes with preserved mounts" }
    Invoke-Native -FilePath "docker" -Arguments ($UpArgs+@("--no-build","--wait","--wait-timeout","180"))
    Assert-PostUpdate -BeforeMounts $BeforeMounts -Name $Container -MountEvidenceDirectory $MountEvidenceDirectory
    Write-Host "[PASS] DevKit update completed"
    Write-Host "UPDATED_TO=$AfterSha"
}
finally {
    # Only our generated temporary override is removed, never a source or data mount.
    if ($OverrideFile -and (Test-Path -LiteralPath $OverrideFile)) { Remove-Item -LiteralPath $OverrideFile -Force }
    if ($PreviousWindowsTempPathExists) { $env:HERMES_WINDOWS_TEMP_CONTAINER_PATH=$PreviousWindowsTempPath }
    else { Remove-Item Env:HERMES_WINDOWS_TEMP_CONTAINER_PATH -ErrorAction SilentlyContinue }
    Set-Location $OriginalLocation
}

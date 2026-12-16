param(
    [Parameter(Mandatory)] [string]$Game,
    [Parameter(Mandatory)] [string]$LoaderBin,
    [Parameter(Mandatory)] [string]$EarlySave,
    [Parameter(Mandatory)] [string]$LateSave,
    [Parameter(Mandatory)] [string]$Output,
    [string]$Archive,
    [string]$LilyBridge,
    [ValidateSet('roster','special','companion')] [string[]]$Phases = @('roster','special','companion')
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath($Output)
$project = Join-Path $root 'game\EnderLilies'
$bin = Join-Path $project 'Binaries\Win64'
$paks = Join-Path $project 'Content\Paks'
$probe = Join-Path $bin 'ue4ss\Mods\SpineCheck\Scripts'
if (Test-Path $root) { throw "Use a new output directory for each run" }
New-Item -ItemType Directory -Path $paks,$probe | Out-Null
Copy-Item "$Game\Engine" "$root\game" -Recurse
Copy-Item "$Game\EnderLilies\Plugins" $project -Recurse
foreach ($name in 'EnderLiliesSteam-Win64-Shipping.exe','turbojpeg.dll') {
    Copy-Item "$Game\EnderLilies\Binaries\Win64\$name" $bin
}
Copy-Item "$LoaderBin\dwmapi.dll" $bin
Copy-Item "$LoaderBin\ue4ss\UE4SS.dll","$LoaderBin\ue4ss\UE4SS-settings.ini" "$bin\ue4ss"
Set-Content "$bin\steam_appid.txt" '1369630' -Encoding ascii
Set-Content "$bin\ue4ss\Mods\mods.txt" 'SpineCheck : 1' -Encoding ascii
Copy-Item "$PSScriptRoot\roster.lua" "$probe\main.lua"
if ($Phases -contains 'special') {
    if (!$LilyBridge) { throw 'The special test needs LilyBridge.dll' }
    Copy-Item -LiteralPath $LilyBridge -Destination "$probe\LilyBridge.dll"
}
foreach ($name in 'EnderLilies-WindowsNoEditor.pak','EnderLilies-WindowsNoEditor.utoc','EnderLilies-WindowsNoEditor.ucas','global.ucas','global.utoc') {
    Copy-Item "$Game\EnderLilies\Content\Paks\$name" $paks
}
if ($Archive) {
    $expected = 'pak','utoc','ucas' | ForEach-Object { "~mods/LilyRuntime_SpineHD_0_P.$_" }
    $zip = [IO.Compression.ZipFile]::OpenRead((Resolve-Path $Archive).Path)
    try {
        if ($zip.Entries.Count -ne 3 -or (Compare-Object $expected $zip.Entries.FullName)) { throw "ZIP layout" }
    } finally { $zip.Dispose() }
    Expand-Archive -LiteralPath $Archive -DestinationPath $paks
    (Get-FileHash $Archive).Hash.ToLower() | Set-Content "$root\zip.sha256"
    Get-ChildItem "$paks\~mods" -File | Get-FileHash | ForEach-Object {
        $_.Hash.ToLower() + '  ' + (Split-Path $_.Path -Leaf)
    } | Set-Content "$root\files.sha256"
}
$pages = (Get-Content "$PSScriptRoot\..\data\pages.json" -Raw | ConvertFrom-Json).entries
$ids = $pages | Where-Object role -eq 'active-summon' | ForEach-Object { $_.texture.Split('/')[4].Split('_')[0] } | Select-Object -Unique
if ($ids.Count -ne 26) { throw 'Spirit count' }
$env:EL_HD_IDS = (($ids | Sort-Object {if ($_ -like 's5*') {0} else {1}}, {$_}) -join ' ')
foreach ($phase in $Phases) {
    $case = Join-Path $root $phase
    $save = if ($phase -eq 'special') { $LateSave } else { $EarlySave }
    $target = "$case\user\Saved\SaveGames"
    New-Item -ItemType Directory -Path $target | Out-Null
    Copy-Item "$save\GameSlot_0.sav","$save\SettingsSlot.sav" $target
    $env:EL_HD_RUN = $case.Replace('\','/')
    $env:EL_HD_PHASE = $phase
    $arguments = @('-dx11','-RenderOffscreen','-NoSound','-NoSteam','-NoSplash','-unattended','-NoGamepad','-windowed','-ResX=1280','-ResY=720','-MultiprocessOSS','-SaveToUserDir',("-UserDir=""$case\user"""),'-ExecCmds="r.VSync 0,t.MaxFPS 60,t.IdleWhenNotForeground 0"')
    $process = Start-Process -WindowStyle Hidden -FilePath "$bin\EnderLiliesSteam-Win64-Shipping.exe" -PassThru -WorkingDirectory $bin -ArgumentList $arguments
    try {
        $end = (Get-Date).AddMinutes(4)
        while (!$process.WaitForExit(500)) {
            if (Test-Path "$case\error.txt") { throw (Get-Content "$case\error.txt" -Raw) }
            if ((Get-Date) -gt $end) { throw "$phase timed out" }
        }
        if ($process.ExitCode -ne 0 -or !(Test-Path "$case\done")) { throw "$phase failed $($process.ExitCode)" }
        if ($phase -eq 'special' -and !(Select-String -Path "$case\bindings.tsv" -Pattern 'launched-ability' -Quiet)) { throw 'Special did not launch' }
        $process.ExitCode | Set-Content "$case\exit.txt"
        Write-Output "$phase completed with $((Get-Content "$case\bindings.tsv").Count) material records"
    } finally {
        if (!$process.HasExited) { $process.Kill(); $process.WaitForExit() }
        Copy-Item "$bin\ue4ss\UE4SS.log" "$case\probe.log"
    }
}

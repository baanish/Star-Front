<#
.SYNOPSIS
Packs the models in unity/ into starfront-art_<version>.nobp.

.DESCRIPTION
Needs a Unity 6000.3.28f1 project that has been through Blueprinter's Project Setup. The mod folder is mirrored into
that project, built there, and the prefabs, materials and .meta files Unity writes are copied back.
#>
param(
    [Parameter(Mandatory)] [string] $BlueprinterProject,
    [Parameter(Mandatory)] [string] $UnityExe,
    [string] $Models,
    [string] $Version = '0.1.0',
    [string] $Out = (Join-Path $PSScriptRoot '../artifacts/art')
)
$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot '../unity/Assets'
$target = Join-Path $BlueprinterProject 'Assets'
$mod = 'Blueprinter/Mods/starfront-art'
New-Item -ItemType Directory -Force $Out, "$source/$mod/Models", "$target/$mod", "$target/Editor" | Out-Null
$Out = (Resolve-Path $Out).Path
if ($Models) { Copy-Item "$Models/*.fbx", "$Models/*.png", "$Models/models.json" "$source/$mod/Models" }

Copy-Item "$source/$mod/*" "$target/$mod" -Recurse -Force
Copy-Item "$source/Editor/StarFrontArt.cs*" "$target/Editor" -Force

$log = Join-Path $Out 'unity.log'
$arguments = @('-batchmode', '-quit', '-projectPath', "`"$BlueprinterProject`"", '-executeMethod', 'StarFrontArt.Build',
    '-artOut', "`"$Out`"", '-artVersion', $Version, '-logFile', "`"$log`"")
$unity = Start-Process $UnityExe -ArgumentList $arguments -PassThru -Wait
Select-String -Path $log -Pattern '^\[art\]|error CS|Exception:|\[Blueprinter\]' | ForEach-Object Line | Select-Object -Unique
if ($unity.ExitCode -ne 0) { throw "Unity exited with $($unity.ExitCode); see $log" }

Copy-Item "$target/$mod/*" "$source/$mod" -Recurse -Force
Copy-Item "$target/Editor/StarFrontArt.cs.meta" "$source/Editor" -Force

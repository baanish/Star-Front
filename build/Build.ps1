#requires -Version 7
param([string]$GameDir = $env:NUCLEAR_OPTION_DIR)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

if (-not $GameDir) {
    $steam = (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction SilentlyContinue).SteamPath
    $libraries = @($steam) + (Select-String -Path "$steam/steamapps/libraryfolders.vdf" -Pattern '"path"\s+"(.+)"').ForEach({ $_.Matches[0].Groups[1].Value -replace '\\', '\' })
    $GameDir = $libraries.ForEach({ Join-Path $_ 'steamapps/common/Nuclear Option' }).Where({ Test-Path (Join-Path $_ 'NuclearOption.exe') }) | Select-Object -First 1
}
if (-not $GameDir) { throw "Nuclear Option not found. Pass -GameDir '<game folder>'." }

$out = Join-Path $root 'artifacts/StarFront'
dotnet build "$root/src/StarFront/StarFront.csproj" -c Release -o $out "-p:GameDir=$GameDir" --nologo -v q
if ($LASTEXITCODE) { throw 'Build failed.' }
Write-Host "Built $out"

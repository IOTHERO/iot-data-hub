# Install Flutter SDK for local mobile builds (matches CI: 3.47.9).
# Uses Flutter China mirrors when pub.dev is unreachable; adds SDK\bin to the user PATH.

$ErrorActionPreference = "Stop"
$Version = "3.47.9"
$Root = Join-Path $env:LOCALAPPDATA "flutter-sdk"
$Bin = Join-Path $Root "bin"

# pub.dev is often blocked here; the engine/SDK still downloads from Google unless you set FLUTTER_STORAGE_BASE_URL.
$env:PUB_HOSTED_URL = "https://pub.flutter-io.cn"
[Environment]::SetEnvironmentVariable("PUB_HOSTED_URL", $env:PUB_HOSTED_URL, "User")
[Environment]::SetEnvironmentVariable("FLUTTER_STORAGE_BASE_URL", $null, "User")
Remove-Item Env:FLUTTER_STORAGE_BASE_URL -ErrorAction SilentlyContinue

if (-not (Test-Path $Bin)) {
  Write-Host "Cloning Flutter stable into $Root ..."
  git clone https://github.com/flutter/flutter.git -b stable --depth 1 $Root
}
Push-Location $Root
git fetch --depth 1 origin tag $Version
git checkout $Version
Pop-Location

$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -notlike "*$([regex]::Escape($Bin))*") {
  [Environment]::SetEnvironmentVariable("Path", "$userPath;$Bin", "User")
  Write-Host "Added $Bin to user PATH (restart the terminal or IDE to pick it up)."
}
$env:Path = "$Bin;$env:Path"

& "$Bin\flutter.bat" config --no-analytics

function Invoke-FlutterPubGet {
  param([string]$StorageBase)
  if ($StorageBase) {
    $env:FLUTTER_STORAGE_BASE_URL = $StorageBase
  } else {
    Remove-Item Env:FLUTTER_STORAGE_BASE_URL -ErrorAction SilentlyContinue
  }
  Push-Location (Join-Path $PSScriptRoot "..\..\mobile" | Resolve-Path)
  & "$Bin\flutter.bat" pub get
  $ok = $LASTEXITCODE -eq 0
  Pop-Location
  return $ok
}

if (-not (Invoke-FlutterPubGet "")) {
  Write-Warning "Google storage blocked (403). Retrying with storage.flutter-io.cn ..."
  if (-not (Invoke-FlutterPubGet "https://storage.flutter-io.cn")) {
    Write-Warning "flutter pub get failed (network). flutter --version may still work; use VPN or run analyze on GitHub Actions."
  }
}

& "$Bin\flutter.bat" doctor -v
Write-Host "Done. From repo: cd mobile; flutter pub get; flutter analyze"
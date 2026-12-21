<#
.SYNOPSIS
  Đóng gói SubStudio bằng PyInstaller (onedir) — Vòng 3, E1.
.DESCRIPTION
  Kết quả: dist\SubStudio\ gồm SubStudio.exe, _internal\, ffmpeg\ (ffmpeg.exe + ffprobe.exe + LICENSE),
  models\ (trống — mô hình tải lần đầu hoặc chép vào), THIRD_PARTY_LICENSES.txt, HUONG_DAN_CAI_DAT.md.
.PARAMETER FfmpegDir
  Thư mục chứa ffmpeg.exe và ffprobe.exe. Mặc định: lấy từ PATH.
.PARAMETER CopyModels
  Tên mô hình chép kèm từ .\models (vd. -CopyModels small,large-v3-turbo). Mặc định: không chép.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\build.ps1
#>
param(
    [string]$FfmpegDir = "",
    [string[]]$CopyModels = @()
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Dist = Join-Path $Root "dist\SubStudio"

Write-Host "== 1. PyInstaller (onedir)"
$sw = [Diagnostics.Stopwatch]::StartNew()
& $Python -m PyInstaller --noconfirm --clean --distpath (Join-Path $Root "dist") --workpath (Join-Path $Root "build") `
    (Join-Path $Root "packaging\SubStudio.spec")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller lỗi ($LASTEXITCODE)" }
Write-Host ("   xong sau {0:N0} s" -f $sw.Elapsed.TotalSeconds)

Write-Host "== 2. FFmpeg đi kèm"
if (-not $FfmpegDir) {
    $cmd = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if (-not $cmd) { throw "Không thấy ffmpeg trong PATH; truyền -FfmpegDir <thư mục chứa ffmpeg.exe>" }
    $FfmpegDir = Split-Path -Parent $cmd.Source
}
$FfDest = Join-Path $Dist "ffmpeg"
New-Item -ItemType Directory -Force $FfDest | Out-Null
foreach ($tool in "ffmpeg.exe", "ffprobe.exe") { Copy-Item (Join-Path $FfmpegDir $tool) $FfDest -Force }
# Giấy phép + README (nguồn, cấu hình) của bản FFmpeg: thường ở thư mục cha của bin\
$FfRoot = Split-Path -Parent $FfmpegDir
foreach ($f in "LICENSE", "README.txt") {
    $src = Join-Path $FfRoot $f
    if (Test-Path $src) { Copy-Item $src (Join-Path $FfDest "FFMPEG_$f") -Force }
}
& (Join-Path $FfDest "ffmpeg.exe") -hide_banner -version | Select-Object -First 1 | Out-File -Encoding utf8 (Join-Path $FfDest "VERSION.txt")

Write-Host "== 3. Tài liệu, giấy phép, thư mục mô hình"
Copy-Item (Join-Path $Root "THIRD_PARTY_LICENSES.txt") $Dist -Force
Copy-Item (Join-Path $Root "docs\HUONG_DAN_CAI_DAT.md") $Dist -Force
$Models = Join-Path $Dist "models"
New-Item -ItemType Directory -Force $Models | Out-Null
"Mô hình nhận dạng được tải về thư mục này ở lần dùng đầu (cần Internet), hoặc chép sẵn thư mục models--… vào đây." |
    Out-File -Encoding utf8 (Join-Path $Models "README.txt")
foreach ($m in $CopyModels) {
    $found = Get-ChildItem (Join-Path $Root "models") -Directory -Filter "models--*--faster-whisper-$m" -ErrorAction SilentlyContinue
    if (-not $found) { throw "Không có mô hình $m trong .\models" }
    Copy-Item $found.FullName $Models -Recurse -Force
}

Write-Host "== 4. Kích thước"
$total = (Get-ChildItem $Dist -Recurse -File | Measure-Object Length -Sum).Sum
$ff = (Get-ChildItem $FfDest -Recurse -File | Measure-Object Length -Sum).Sum
$mdl = (Get-ChildItem $Models -Recurse -File | Measure-Object Length -Sum).Sum
"{0,-28}{1,10:N0} MB" -f "Toàn bộ dist\SubStudio", ($total / 1MB)
"{0,-28}{1,10:N0} MB" -f "  trong đó ffmpeg\", ($ff / 1MB)
"{0,-28}{1,10:N0} MB" -f "  trong đó models\", ($mdl / 1MB)
"{0,-28}{1,10:N0} MB" -f "  ứng dụng (còn lại)", (($total - $ff - $mdl) / 1MB)
Write-Host "Xong: $Dist"

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$SimApp = Join-Path $Root "sim_app"
$Build = Join-Path $Root "build_setup"
$DistDir = Join-Path $Root "dist"
$PyBase = "C:\Users\Rulis\AppData\Local\Python\bin\python.exe"
$Csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"

New-Item -ItemType Directory -Force -Path $Build, $DistDir | Out-Null

Write-Host "[1/5] Generating app.ico..."
& $PyBase (Join-Path $PSScriptRoot "make_icon.py")
if ($LASTEXITCODE -ne 0) { throw "icon failed" }
$Ico = Join-Path $PSScriptRoot "app.ico"

Write-Host "[2/5] Preparing clean isolated build venv..."
$VenvDir = Join-Path $Build ".venv"
$VenvPy = Join-Path $VenvDir "Scripts\python.exe"
if ((Test-Path $VenvDir) -and -not (Test-Path (Join-Path $VenvDir "Scripts\pip.exe"))) {
    Remove-Item -Recurse -Force $VenvDir
}
if (-not (Test-Path $VenvPy)) {
    & $PyBase -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) { throw "venv failed" }
}
& $VenvPy -c "import PyInstaller, mujoco, websockets, numpy, serial" 2>$null
if ($LASTEXITCODE -ne 0) {
    & $VenvPy -m pip install --upgrade pip --quiet
    & $VenvPy -m pip install pyinstaller "mujoco>=3.2.0" "websockets>=12.0" "numpy>=1.26.0" "pyserial>=3.5"
    if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
} else {
    Write-Host "  (build venv packages already installed — skipping pip)"
}

Write-Host "[3/5] Building standalone MiniSumo3DLab.exe (PyInstaller --onedir)..."
$StageAssets = Join-Path $Build "stage_assets"
if (Test-Path $StageAssets) { Remove-Item -Recurse -Force $StageAssets }
New-Item -ItemType Directory -Force -Path $StageAssets | Out-Null
Copy-Item -Recurse -Force (Join-Path $SimApp "assets\*") $StageAssets
if (Test-Path (Join-Path $StageAssets "mark84_export")) {
    Remove-Item -Recurse -Force (Join-Path $StageAssets "mark84_export")
}
Get-ChildItem -Path $StageAssets -Directory -Filter "*_orig_bak" | Remove-Item -Recurse -Force

$PyDist = Join-Path $Build "pydist"
$PyWork = Join-Path $Build "pywork"
if (Test-Path $PyDist) { Remove-Item -Recurse -Force $PyDist }

& $VenvPy -m PyInstaller `
    --noconfirm --clean --onedir --noconsole `
    --name "MiniSumo3DLab" `
    --icon "$Ico" `
    --distpath "$PyDist" `
    --workpath "$PyWork" `
    --specpath "$Build" `
    --paths "$SimApp" `
    --collect-all mujoco `
    --hidden-import websockets `
    --hidden-import serial `
    --hidden-import serial.tools.list_ports `
    --hidden-import server `
    --hidden-import hardware_bridge `
    --add-data "$SimApp\index.html;." `
    --add-data "$SimApp\style.css;." `
    --add-data "$SimApp\app.js;." `
    --add-data "$SimApp\README_SIMULADOR.md;." `
    --add-data "$SimApp\REPORTE_BANCO_PRUEBAS.md;." `
    --add-data "$SimApp\bench_results.csv;." `
    --add-data "$SimApp\vendor;vendor" `
    --add-data "$StageAssets;assets" `
    "$SimApp\launcher.py"
if ($LASTEXITCODE -ne 0) { throw "pyinstaller failed" }

# Also bundle firmware & KiCad renders inside extras/
$AppOut = Join-Path $PyDist "MiniSumo3DLab"
New-Item -ItemType Directory -Force -Path (Join-Path $AppOut "extras\firmware_sumo_esp32_c3"), (Join-Path $AppOut "extras\pcb_kicad_renders"), (Join-Path $AppOut "extras\pcb_v2_kicad_renders") | Out-Null
Copy-Item -Recurse -Force (Join-Path $Root "firmware\sumo_esp32_c3\*") (Join-Path $AppOut "extras\firmware_sumo_esp32_c3")
Copy-Item -Recurse -Force (Join-Path $Root "pcb\kicad_renders\*") (Join-Path $AppOut "extras\pcb_kicad_renders")
Copy-Item -Recurse -Force (Join-Path $Root "pcb_v2\kicad_renders\*") (Join-Path $AppOut "extras\pcb_v2_kicad_renders")
Copy-Item -Force (Join-Path $Root "sim\REPORTE_SIMULACION_Y_FALLOS.md") (Join-Path $AppOut "extras\")

Write-Host "[4/5] Compressing standalone payload.zip..."
$PayloadZip = Join-Path $Build "payload.zip"
if (Test-Path $PayloadZip) { Remove-Item -Force $PayloadZip }
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory($AppOut, $PayloadZip, [System.IO.Compression.CompressionLevel]::Optimal, $false)
Write-Host ("Payload ZIP size: {0:N2} MB" -f ((Get-Item $PayloadZip).Length / 1MB))

Write-Host "[5/5] Compiling Mini-Sumo-3D-Lab-Setup-v3.8.0.exe..."
$SetupExe = Join-Path $DistDir "Mini-Sumo-3D-Lab-Setup-v3.8.0.exe"
if (Test-Path $SetupExe) { Remove-Item -Force $SetupExe }

& $Csc /target:winexe /platform:x64 /optimize+ `
    /out:"$SetupExe" `
    /win32icon:"$Ico" `
    /r:System.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /r:System.Management.dll `
    /resource:"$PayloadZip,payload.zip" `
    (Join-Path $PSScriptRoot "Installer.cs")
if ($LASTEXITCODE -ne 0) { throw "csc compile failed" }

Write-Host ("DONE! Setup EXE: {0} ({1:N2} MB)" -f $SetupExe, ((Get-Item $SetupExe).Length / 1MB))

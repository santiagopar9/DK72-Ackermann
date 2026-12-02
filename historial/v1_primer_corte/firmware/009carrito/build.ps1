param (
    [string]$Target = "build"
)

# Cargar rutas de OSS CAD Suite
$env:PATH = "C:\oss-cad-suite\bin;C:\oss-cad-suite\lib;" + $env:PATH

$ErrorActionPreference = "Stop"

# 1. Asegurar carpeta de salida
if (!(Test-Path -Path "build")) {
    New-Item -ItemType Directory -Path "build" | Out-Null
}

try {
    # ETAPA 1: Síntesis
    Write-Host "`n--- [1/4] ETAPA 1: Sintesis con Yosys ---" -ForegroundColor Cyan
    yosys -p "read_verilog top.v i2c_ads1115.v joystick_decoder.v pwm.v eje_trasero_sentido.v eje_trasero_velocidad.v eje_delantero_sentido.v eje_delantero_posicion.v quad_decoder.v; synth_gowin -top top -json build/top.json"
    if ($LASTEXITCODE -ne 0) { throw "Error en la etapa de sintesis (Yosys)" }

    # ETAPA 2: Place & Route
    Write-Host "`n--- [2/4] ETAPA 2: Place & Route con nextpnr-himbaechel ---" -ForegroundColor Cyan
    nextpnr-himbaechel.exe --json build/top.json --write build/top_pnr.json --device GW1NR-LV9QN88PC6/I5 --vopt family=GW1N-9C --vopt cst=tangnano9k.cst
    if ($LASTEXITCODE -ne 0) { throw "Error en la etapa de Place & Route (nextpnr)" }

    # ETAPA 3: Generación del Bitstream
    Write-Host "`n--- [3/4] ETAPA 3: Empaquetado de Bitstream con gowin_pack ---" -ForegroundColor Cyan
    gowin_pack -d GW1N-9C -o build/top.fs build/top_pnr.json
    if ($LASTEXITCODE -ne 0) { throw "Error en la generacion del bitstream (gowin_pack)" }

    # ETAPA 4: Carga a la FPGA
    if ($Target -eq "prog") {
        Write-Host "`n--- [4/4] ETAPA 4: Cargando bitstream con openFPGALoader ---" -ForegroundColor Cyan
        openFPGALoader -b tangnano9k build/top.fs
        if ($LASTEXITCODE -ne 0) { throw "Error al cargar la FPGA (openFPGALoader)" }
        Write-Host "`n[✓] ¡Proceso completado con exito y FPGA cargada!" -ForegroundColor Green
    } else {
        Write-Host "`n[✓] Compilacion completada con exito." -ForegroundColor Green
    }
}
catch {
    Write-Host "`n[X] ERROR DURANTE EL PROCESO: $_" -ForegroundColor Red
    exit 1
}.\build.ps1 prog

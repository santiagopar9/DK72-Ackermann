param (
    [string]$Target = "build"
)

$env:PATH = "C:\oss-cad-suite\bin;C:\oss-cad-suite\lib;" + $env:PATH
$ErrorActionPreference = "Stop"

if (!(Test-Path -Path "build")) {
    New-Item -ItemType Directory -Path "build" | Out-Null
}

try {
    Write-Host "`n--- [1/4] ETAPA 1: Sintesis con Yosys ---" -ForegroundColor Cyan
    yosys -p "read_verilog top.v i2c_master_generico.v i2c_arbitro.v ads1115_driver.v as5600_driver.v as5600_a_grados.v vl53l0x_driver.v vl53l0x_bringup.v oled_driver.v uart_rx.v uart_tx.v protocolo_app.v telemetria_tx.v joystick_decoder.v selector_fuente.v modo_selector.v eje_delantero_posicion.v control_direccion.v control_traccion.v medidor_velocidad.v pulsos_a_grados.v parpadeo.v logica_auto.v pwm.v quad_decoder.v; synth_gowin -top top -json build/top.json"
    if ($LASTEXITCODE -ne 0) { throw "Error en la etapa de sintesis (Yosys)" }

    Write-Host "`n--- [2/4] ETAPA 2: Place & Route con nextpnr-himbaechel ---" -ForegroundColor Cyan
    nextpnr-himbaechel.exe --json build/top.json --write build/top_pnr.json --device GW1NR-LV9QN88PC6/I5 --vopt family=GW1N-9C --vopt cst=tangnano9k.cst
    if ($LASTEXITCODE -ne 0) { throw "Error en la etapa de Place & Route (nextpnr)" }

    Write-Host "`n--- [3/4] ETAPA 3: Empaquetado de Bitstream con gowin_pack ---" -ForegroundColor Cyan
    gowin_pack -d GW1N-9C -o build/top.fs build/top_pnr.json
    if ($LASTEXITCODE -ne 0) { throw "Error en la generacion del bitstream (gowin_pack)" }

    if ($Target -eq "prog") {
        # Carga TEMPORAL: va a la SRAM interna de la FPGA.
        # Se borra al desconectar la alimentacion o el USB. Util mientras
        # se esta depurando codigo, porque es mas rapido y no gasta ciclos
        # de escritura de la flash.
        Write-Host "`n--- [4/4] ETAPA 4: Cargando bitstream a SRAM (temporal) ---" -ForegroundColor Cyan
        openFPGALoader -b tangnano9k build/top.fs
        if ($LASTEXITCODE -ne 0) { throw "Error al cargar la FPGA (openFPGALoader)" }
        Write-Host "`n[OK] FPGA cargada en SRAM. Se borra si se desconecta la alimentacion." -ForegroundColor Green
    }
    elseif ($Target -eq "flash") {
        # Carga PERMANENTE: se graba en la memoria flash SPI externa de la
        # Tang Nano 9K. Al encender (con bateria, sin PC ni USB), la FPGA
        # lee la flash sola y se autoconfigura. Usar solo cuando el codigo
        # ya este probado y listo para la demo/entrega final.
        Write-Host "`n--- [4/4] ETAPA 4: Grabando bitstream en FLASH (permanente) ---" -ForegroundColor Cyan
        openFPGALoader -b tangnano9k -f build/top.fs
        if ($LASTEXITCODE -ne 0) { throw "Error al grabar la flash (openFPGALoader)" }
        Write-Host "`n[OK] Bitstream grabado en flash. El carro ahora arranca solo, sin PC ni USB." -ForegroundColor Green
    }
    else {
        Write-Host "`n[OK] Compilacion completada con exito." -ForegroundColor Green
        Write-Host "Usa '.\build.ps1 prog' para cargar temporal (SRAM) o '.\build.ps1 flash' para grabar permanente." -ForegroundColor Yellow
    }
}
catch {
    Write-Host "`n[X] ERROR DURANTE EL PROCESO: $_" -ForegroundColor Red
    exit 1
}

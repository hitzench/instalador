@echo off

:: ==================================================================
:: == Script per llançar l'instalador amb permisos d'Administrador ==
:: ==================================================================

:: Pas 1: Comprovar si ja tenim permisos d'administrador.
>nul 2>&1 "%SYSTEMROOT%\system32\cacls.exe" "%SYSTEMROOT%\system32\config\system"

:: Si la comanda anterior ha donat un error, no som administradors.
if '%errorlevel%' NEQ '0' (
    echo.
    echo [!] No tenim permisos d'administrador. Demanant elevacio...
    echo.
    
    :: Pas 2: Utilitzem PowerShell per tornar a llançar aquest mateix script demanant permisos.
    powershell.exe -Command "Start-Process -FilePath '%~s0' -Verb RunAs"
    
    :: Sortim de l'execució actual.
    exit /b
)

:: Pas 3: Si hem arribat fins aquí, JA SOM ADMINISTRADORS!
:: Assegurem-nos que estem a la carpeta correcta on es troba l'script.
cd /d "%~dp0"

:: Ara sí, executem el nostre script de Python amb tots els poders!
echo.
echo [OK] Permisos d'administrador concedits. Llançant instalador...
echo.
python instalador.py
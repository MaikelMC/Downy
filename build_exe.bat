@echo off
REM build_exe.bat - Script para compilar el ejecutable
REM Ejecutar desde la carpeta del proyecto

echo ========================================
echo  Compilando Limpiador de Descargas
echo ========================================
echo.

REM Verificar que estamos en la carpeta correcta
if not exist "manage.py" (
    echo ERROR: Ejecuta este script desde la carpeta del proyecto
    echo        donde esta manage.py
    pause
    exit /b 1
)

REM Activar entorno virtual si existe
if exist "venv\Scripts\activate.bat" (
    echo Activando entorno virtual...
    call venv\Scripts\activate.bat
)

REM Instalar dependencias necesarias
echo.
echo [1/4] Instalando dependencias...
pip install pywebview pyinstaller django watchdog --quiet

REM Limpiar builds anteriores
echo.
echo [2/4] Limpiando builds anteriores...
if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist

REM Asegurarse de que la base de datos existe
echo.
echo [3/4] Preparando base de datos...
python manage.py migrate --run-syncdb
python setup_inicial.py

REM Compilar con PyInstaller
echo.
echo [4/4] Compilando ejecutable...
echo        Esto puede tardar varios minutos...
echo.
pyinstaller build.spec --clean --noconfirm

echo.
echo ========================================
if exist "dist\LimpiadorDescargas.exe" (
    echo  EXITO! Ejecutable creado en:
    echo  dist\LimpiadorDescargas.exe
    echo.
    echo  Puedes mover el archivo .exe a cualquier
    echo  carpeta y ejecutarlo directamente.
) else (
    echo  ERROR: No se pudo crear el ejecutable
    echo  Revisa los errores anteriores
)
echo ========================================
echo.
pause

@echo off
:: ============================================================
:: build_launcher.bat
:: Gera o launcher.exe via PyInstaller
:: Execute UMA VEZ na máquina de desenvolvimento.
:: O launcher.exe resultante é distribuído para os usuários.
:: ============================================================

echo.
echo  ====================================================
echo   Cofre — Build do Launcher
echo  ====================================================
echo.

:: Verifica se PyInstaller está instalado
python -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo  [ERRO] PyInstaller nao encontrado.
    echo  Instale com:  pip install pyinstaller
    echo.
    pause
    exit /b 1
)

echo  Compilando launcher.py ...
echo.

python -m PyInstaller ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name="CofresLauncher" ^
    --hidden-import=tkinter ^
    --hidden-import=urllib ^
    --hidden-import=json ^
    --hidden-import=threading ^
    --hidden-import=subprocess ^
    --hidden-import=pathlib ^
    launcher.py

if errorlevel 1 (
    echo.
    echo  [ERRO] Build falhou. Veja as mensagens acima.
    pause
    exit /b 1
)

echo.
echo  ====================================================
echo   launcher.exe gerado em: dist\CofresLauncher.exe
echo  ====================================================
echo.
echo  Distribua esse arquivo para os usuarios.
echo  Eles so precisam do CofresLauncher.exe - o resto
echo  sera baixado automaticamente do GitHub.
echo.
pause

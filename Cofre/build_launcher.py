"""
build_launcher.py
Roda no seu PC (com Python + PyInstaller instalados) e gera o launcher.exe.

USO:
    pip install pyinstaller
    python build_launcher.py
"""

import subprocess
import sys
import os

# Garante que o script roda sempre a partir da sua própria pasta
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# ── Ícone opcional (coloque um cofre.ico na mesma pasta) ──
ICON = "cofre.ico" if os.path.exists("cofre.ico") else None

cmd = [
    sys.executable, "-m", "PyInstaller",
    "--onefile",                        # tudo num único .exe
    "--windowed",                       # sem janela de console
    "--name", "CofireLauncher",
    "--clean",
]

if ICON:
    cmd += ["--icon", ICON]

cmd += ["launcher.py"]

print("Gerando CofireLauncher.exe ...")
result = subprocess.run(cmd)

if result.returncode == 0:
    print("\nPronto! -> dist/CofireLauncher.exe")
    print("Suba esse arquivo no GitHub Release e distribua para as maquinas.")
else:
    print("\nFalha no build. Veja o log acima.")
    sys.exit(1)
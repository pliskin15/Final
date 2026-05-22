"""
release.py
──────────
Script de release completo. Faz tudo de uma vez:

  1. Compila Cofre.exe com PyInstaller
  2. Copia os arquivos .py e .env para a pasta release/
  3. Gera o version.json
  4. Faz commit + push para o GitHub (branch updates)

Pré-requisitos:
  pip install pyinstaller
  git instalado e configurado

Uso:
  python release.py
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

# ── Configurações — EDITE AQUI ───────────────────────────────────────────── #

BASE_URL    = "https://raw.githubusercontent.com/pliskin15/Cofre/updates/updates/latest"
REPO_DIR    = Path(".")           # raiz do seu repositório local
RELEASE_DIR = REPO_DIR / "updates" / "latest"
MAIN_PY  = REPO_DIR / "menu_principal.py"  # entry point do Cofre
EXE_NAME    = "Cofre"

# Arquivos .py / outros que devem ser distribuídos junto com o .exe
EXTRAS = [
    # raiz
    "menu_principal.py",
    "codigos_cofres.json",       # mapa serial → loja
    # core/
    "core/__init__.py",
    "core/theme.py",
    "core/ui_theme.py",          # shim — remover quando não mais necessário
    "core/database.py",
    "core/supabase_config.py",
    "core/memorando_service.py",
    "core/lojas.py",
    # brinks/
    "brinks/__init__.py",
    "brinks/painel.py",
    "brinks/creditos.py",
    "brinks/depositos.py",
    # prossegur/
    "prossegur/__init__.py",
    "prossegur/painel.py",
    "prossegur/creditos.py",
    "prossegur/depositos.py",
    # conciliacao/
    "conciliacao/__init__.py",
    "conciliacao/cartao.py",
    "conciliacao/pix_maquineta.py",
    "conciliacao/pix_qrcode.py",
]

EXCLUIR_DO_MANIFEST = {"launcher.exe", "version.json"}

# ── Helpers ───────────────────────────────────────────────────────────────── #

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def run(cmd: list, **kwargs):
    print(f"  $ {' '.join(str(c) for c in cmd)}")
    result = subprocess.run(cmd, **kwargs)
    if result.returncode != 0:
        print(f"[ERRO] Comando falhou com código {result.returncode}")
        sys.exit(result.returncode)


# ── Etapas ────────────────────────────────────────────────────────────────── #

def passo1_compilar():
    print("\n[1/4] Compilando Cofre.exe com PyInstaller...")
    run([
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--noconsole",
        f"--name={EXE_NAME}",
        str(MAIN_PY),
    ])
    exe_gerado = REPO_DIR / "dist" / f"{EXE_NAME}.exe"
    if not exe_gerado.exists():
        print(f"[ERRO] {exe_gerado} não foi gerado.")
        sys.exit(1)
    print(f"  ✔  {exe_gerado} gerado.")
    return exe_gerado


def passo2_copiar(exe_gerado: Path):
    print(f"\n[2/4] Copiando arquivos para {RELEASE_DIR}...")
    RELEASE_DIR.mkdir(parents=True, exist_ok=True)

    # Copia o .exe
    dst_exe = RELEASE_DIR / f"{EXE_NAME}.exe"
    shutil.copy2(exe_gerado, dst_exe)
    print(f"  ✔  {dst_exe.name}")

    # Copia os extras (preservando subpastas)
    for nome in EXTRAS:
        src = REPO_DIR / nome
        dst = RELEASE_DIR / nome
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            print(f"  ✔  {nome}")
        else:
            print(f"  ⚠  {nome} não encontrado — ignorado.")


def passo3_manifest():
    print("\n[3/4] Gerando version.json...")
    arquivos = {}
    for p in sorted(RELEASE_DIR.rglob("*")):
        if not p.is_file():
            continue
        if p.name in EXCLUIR_DO_MANIFEST:
            continue
        rel = p.relative_to(RELEASE_DIR).as_posix()
        arquivos[rel] = {"sha256": sha256(p), "size": p.stat().st_size}

    manifest = {"base_url": BASE_URL, "files": arquivos}
    out = RELEASE_DIR / "version.json"
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"  ✔  {len(arquivos)} arquivo(s) no manifesto.")
    for nome, meta in arquivos.items():
        print(f"     {nome:<45}  {meta['size']/1024:>8.1f} KB")


def passo4_push():
    import shutil
    print("\n[4/4] Fazendo commit e push para o GitHub...")
    
    REPO_TMP = Path(os.environ["USERPROFILE"]) / "cofre_release_tmp"
    
    # Limpa e clona
    if REPO_TMP.exists():
        shutil.rmtree(REPO_TMP, ignore_errors=True)
    
    run(["git", "clone", "--branch", "updates", "--single-branch",
            "https://github.com/pliskin15/Contabilidade.git", str(REPO_TMP)])
        
    latest_tmp = REPO_TMP / "updates" / "latest"
    latest_tmp.mkdir(parents=True, exist_ok=True)
    
    # Copia os arquivos de release
    for f in RELEASE_DIR.rglob("*"):
        if f.is_file():
            dst_f = latest_tmp / f.relative_to(RELEASE_DIR)
            dst_f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst_f)
    
    # Commit e push
    os.chdir(REPO_TMP)
    run(["git", "add", "updates/latest/"])
    run(["git", "commit", "-m", "chore: release update"])
    run(["git", "push", "origin", "updates"])
    os.chdir(REPO_DIR)
    
    print("\n✅  Release publicado! O launcher vai detectar na próxima execução.")


# ── Main ──────────────────────────────────────────────────────────────────── #

if __name__ == "__main__":
    print("=" * 55)
    print("  Cofre — Script de Release")
    print("=" * 55)

    exe = passo1_compilar()
    passo2_copiar(exe)
    passo3_manifest()
    passo4_push()

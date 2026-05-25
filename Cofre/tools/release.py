"""
tools/release.py
────────────────
Script de release do Cofre. Executa na raiz do projeto:

    python tools/release.py [--skip-build] [--skip-push]

Passos:
  1. Compila Cofre.exe com PyInstaller          (--skip-build pula)
  2. Copia arquivos para updates/latest/
  3. Gera version.json com SHA-256 de cada arquivo
  4. Commit + push na branch 'updates'          (--skip-push pula)

Pré-requisitos:
  pip install pyinstaller
  git configurado com acesso ao repositório
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

# ── Configurações ────────────────────────────────────────────────────────── #

REPO_DIR    = Path(__file__).resolve().parent.parent   # raiz do projeto
RELEASE_DIR = REPO_DIR / "updates" / "latest"
MAIN_PY     = REPO_DIR / "menu_principal.py"
EXE_NAME    = "Cofre"

BASE_URL = (
    "https://raw.githubusercontent.com/pliskin15/Cofre/updates/updates/latest"
)

# Arquivos distribuídos junto com o .exe (subpastas preservadas)
EXTRAS = [
    "menu_principal.py",
    "codigos_cofres.json",
    "core/__init__.py",
    "core/theme.py",
    "core/ui_theme.py",
    "core/database.py",
    "core/supabase_config.py",
    "core/memorando_service.py",
    "core/lojas.py",
    "brinks/__init__.py",
    "brinks/painel.py",
    "brinks/creditos.py",
    "brinks/depositos.py",
    "prossegur/__init__.py",
    "prossegur/painel.py",
    "prossegur/creditos.py",
    "prossegur/depositos.py",
    "conciliacao/__init__.py",
    "conciliacao/cartao.py",
    "conciliacao/pix_maquineta.py",
    "conciliacao/pix_qrcode.py",
]

# Nunca entram no manifesto (launcher não os sobrescreve)
EXCLUIR_DO_MANIFEST = {"launcher.exe", "version.json"}

# ── Helpers ───────────────────────────────────────────────────────────────── #

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def run(cmd: list[str | Path], **kwargs) -> subprocess.CompletedProcess:
    print(f"  $ {' '.join(str(c) for c in cmd)}")
    result = subprocess.run(cmd, **kwargs)
    if result.returncode != 0:
        print(f"[ERRO] Comando falhou (código {result.returncode})")
        sys.exit(result.returncode)
    return result


def _git(*args, cwd=None) -> subprocess.CompletedProcess:
    return run(["git", *args], cwd=cwd or REPO_DIR)


# ── Passos ────────────────────────────────────────────────────────────────── #

def passo1_compilar() -> Path:
    print("\n[1/4] Compilando Cofre.exe com PyInstaller...")
    run([
        sys.executable, "-m", "PyInstaller",
        "--onefile",
        "--noconsole",
        f"--name={EXE_NAME}",
        str(MAIN_PY),
    ], cwd=REPO_DIR)

    exe = REPO_DIR / "dist" / f"{EXE_NAME}.exe"
    if not exe.exists():
        print(f"[ERRO] {exe} não foi gerado.")
        sys.exit(1)
    print(f"  ✔  {exe.name} gerado.")
    return exe


def passo2_copiar(exe: Path) -> None:
    print(f"\n[2/4] Copiando arquivos para {RELEASE_DIR.relative_to(REPO_DIR)}...")
    RELEASE_DIR.mkdir(parents=True, exist_ok=True)

    dst_exe = RELEASE_DIR / f"{EXE_NAME}.exe"
    shutil.copy2(exe, dst_exe)
    print(f"  ✔  {EXE_NAME}.exe")

    for nome in EXTRAS:
        src = REPO_DIR / nome
        dst = RELEASE_DIR / nome
        if src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            print(f"  ✔  {nome}")
        else:
            print(f"  ⚠  {nome} não encontrado — ignorado.")


def passo3_manifest() -> None:
    print("\n[3/4] Gerando version.json...")
    arquivos: dict[str, dict] = {}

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

    total_kb = sum(m["size"] for m in arquivos.values()) / 1024
    print(f"  ✔  {len(arquivos)} arquivo(s)  —  {total_kb:.0f} KB total")
    for nome, meta in arquivos.items():
        print(f"     {nome:<48}  {meta['size']/1024:>7.1f} KB")


def passo4_push() -> None:
    """
    Commit + push dos arquivos em updates/latest/ para a branch 'updates'.
    Usa o repositório local já clonado — não faz clone extra.
    Requer que a branch 'updates' já exista no remoto.
    """
    print("\n[4/4] Commitando e fazendo push...")

    # Garante que estamos na branch certa ou cria tracking local
    res = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=REPO_DIR, capture_output=True, text=True,
    )
    branch_atual = res.stdout.strip()

    if branch_atual != "updates":
        # Tenta fazer checkout; se não existir, cria do remoto
        r = subprocess.run(
            ["git", "checkout", "updates"],
            cwd=REPO_DIR, capture_output=True,
        )
        if r.returncode != 0:
            run(["git", "checkout", "-b", "updates",
                 "--track", "origin/updates"], cwd=REPO_DIR)

    _git("add", "updates/latest/")

    # Verifica se há algo para commitar
    status = subprocess.run(
        ["git", "diff", "--cached", "--quiet"],
        cwd=REPO_DIR,
    )
    if status.returncode == 0:
        print("  ℹ  Nenhuma alteração para commitar — release já está atualizado.")
        return

    _git("commit", "-m", "chore: release update")
    _git("push", "origin", "updates")
    print("\n  ✅  Release publicado! Launcher detectará na próxima execução.")


# ── Main ──────────────────────────────────────────────────────────────────── #

def main() -> None:
    parser = argparse.ArgumentParser(description="Script de release do Cofre")
    parser.add_argument("--skip-build", action="store_true",
                        help="Pula compilação PyInstaller (usa .exe existente em dist/)")
    parser.add_argument("--skip-push",  action="store_true",
                        help="Pula commit e push para o GitHub")
    args = parser.parse_args()

    print("=" * 58)
    print("  Cofre — Script de Release")
    print("=" * 58)
    print(f"  Projeto:  {REPO_DIR}")
    print(f"  Release:  {RELEASE_DIR.relative_to(REPO_DIR)}")

    if args.skip_build:
        exe = REPO_DIR / "dist" / f"{EXE_NAME}.exe"
        if not exe.exists():
            print(f"\n[ERRO] --skip-build informado mas {exe} não existe.")
            sys.exit(1)
        print(f"\n[1/4] Build pulado — usando {exe.name} existente.")
    else:
        exe = passo1_compilar()

    passo2_copiar(exe)
    passo3_manifest()

    if args.skip_push:
        print("\n[4/4] Push pulado (--skip-push).")
        print(f"  Arquivos prontos em: {RELEASE_DIR}")
    else:
        passo4_push()


if __name__ == "__main__":
    main()

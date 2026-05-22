"""
gerar_manifest.py
─────────────────
Execute este script na pasta raiz do projeto ANTES de fazer push para o GitHub.
Ele varre a pasta de release e gera o version.json necessário para o launcher.

Uso:
    python gerar_manifest.py

O arquivo version.json gerado deve ser colocado em:
    updates/latest/version.json   (no repositório GitHub, branch updates)
"""

import hashlib
import json
import os
import sys
from pathlib import Path

# ── Configurações ────────────────────────────────────────────────────────── #

# URL base de onde o launcher vai BAIXAR os arquivos.
# Formato: raw.githubusercontent.com/<usuario>/<repo>/<branch>/<pasta>
BASE_URL = "https://raw.githubusercontent.com/pliskin15/Cofre/updates/updates/latest"

# Pasta local que contém os arquivos de release (Cofre.exe + subpastas core/, brinks/ etc.)
# Ajuste para o caminho real na sua máquina.
RELEASE_DIR = Path("./release")   # <- altere se necessário

# Arquivos que o launcher NUNCA deve sobrescrever
EXCLUIR = {"launcher.exe", "updater_config.json", "version.txt", "version.json"}

# Extensões que serão incluídas no manifesto (deixe vazio para incluir tudo)
EXTENSOES = {".exe", ".py", ".json", ".env"}

# ── Helpers ───────────────────────────────────────────────────────────────── #

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def coletar_arquivos(pasta: Path) -> dict:
    """Retorna dict  {caminho_relativo: {sha256, size}}"""
    arquivos = {}
    for p in sorted(pasta.rglob("*")):
        if not p.is_file():
            continue
        if p.name in EXCLUIR:
            continue
        if EXTENSOES and p.suffix.lower() not in EXTENSOES:
            continue

        rel = p.relative_to(pasta).as_posix()   # sempre "/" como separador
        arquivos[rel] = {
            "sha256": sha256(p),
            "size":   p.stat().st_size,
        }
    return arquivos


# ── Main ──────────────────────────────────────────────────────────────────── #

def main():
    if not RELEASE_DIR.exists():
        print(f"[ERRO] Pasta de release não encontrada: {RELEASE_DIR.resolve()}")
        print("Crie a pasta 'release/' e coloque lá os arquivos do app (Cofre.exe, .py, etc.)")
        sys.exit(1)

    print(f"Varrendo: {RELEASE_DIR.resolve()}")
    arquivos = coletar_arquivos(RELEASE_DIR)

    if not arquivos:
        print("[AVISO] Nenhum arquivo encontrado com as extensões configuradas.")
        sys.exit(1)

    manifest = {
        "base_url": BASE_URL,
        "files":    arquivos,
    }

    out = Path("version.json")
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n✔  version.json gerado com {len(arquivos)} arquivo(s):\n")
    total = 0
    for nome, meta in arquivos.items():
        kb = meta["size"] / 1024
        print(f"   {nome:<45}  {kb:>8.1f} KB   {meta['sha256'][:12]}…")
        total += meta["size"]

    print(f"\n   Total: {total / 1024 / 1024:.2f} MB")
    print(f"\n➡  Copie 'version.json' para a pasta  updates/latest/  no GitHub (branch updates).")


if __name__ == "__main__":
    main()

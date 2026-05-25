"""
launcher.py — Cofre
Compilar: pyinstaller --onefile --noconsole --name launcher launcher.py

Fluxo:
  1. Baixa version.json do GitHub (branch updates)
  2. Compara SHA-256 de cada arquivo local com o manifesto
  3. Baixa apenas o que mudou, para arquivos .tmp
  4. Verifica integridade de cada .tmp antes de aplicar
  5. Aplica atomicamente e abre Cofre.exe
  6. Sem conexão → abre versão atual sem atualizar
"""

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
import tkinter as tk
from tkinter import messagebox, ttk

# ── Configurações ─────────────────────────────────────────────────────────── #

MANIFEST_URL = (
    "https://raw.githubusercontent.com/pliskin15/Cofre/updates"
    "/updates/latest/version.json"
)
APP_EXE  = "Cofre.exe"

# Arquivos que o launcher nunca sobrescreve em si mesmo
EXCLUDE = {"launcher.exe", "updater_config.json"}

# Tempo máximo de espera por resposta do GitHub (segundos)
TIMEOUT_MANIFEST = 15
TIMEOUT_DOWNLOAD = 90


# ── Helpers ───────────────────────────────────────────────────────────────── #

def app_dir() -> Path:
    """Retorna o diretório onde o executável (ou script) está."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).parent


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def atomic_replace(src: Path, dst: Path) -> None:
    """Move src → dst criando subpastas se necessário."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    os.replace(src, dst)


def build_url(base: str, rel_path: str) -> str:
    """Monta URL preservando separadores de subpastas."""
    # Normaliza separadores Windows → / e codifica caracteres especiais,
    # mas preserva as barras que separam pastas.
    parts = rel_path.replace("\\", "/").split("/")
    return base.rstrip("/") + "/" + "/".join(quote(p) for p in parts)


def local_version(root: Path) -> str:
    """Lê o arquivo version.txt local (gerado pelo launcher após update)."""
    vf = root / "version.txt"
    if vf.exists():
        return vf.read_text(encoding="utf-8").strip()
    return "desconhecida"


# ── Interface ─────────────────────────────────────────────────────────────── #

class Launcher(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Cofre — Atualizador")
        self.geometry("480x220")
        self.resizable(False, False)
        self.configure(bg="#0d1b2a")
        self._center()
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _center(self) -> None:
        self.update_idletasks()
        x = (self.winfo_screenwidth()  - 480) // 2
        y = (self.winfo_screenheight() - 220) // 2
        self.geometry(f"480x220+{x}+{y}")

    def _build_ui(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "TProgressbar",
            troughcolor="#1e2e3e",
            background="#1a8cff",
            thickness=10,
        )

        tk.Label(
            self,
            text="Cofre — Verificando atualizações",
            bg="#0d1b2a", fg="#ffffff",
            font=("Segoe UI Semibold", 11),
        ).pack(anchor="w", padx=16, pady=(14, 2))

        # Versão local
        self._lbl_ver = tk.Label(
            self,
            text=f"Versão local: {local_version(app_dir())}",
            bg="#0d1b2a", fg="#4a6a8a",
            font=("Segoe UI", 8),
        )
        self._lbl_ver.pack(anchor="w", padx=16)

        ttk.Separator(self).pack(fill="x", padx=16, pady=(6, 0))

        self._lbl_status = tk.Label(
            self,
            text="Conectando...",
            bg="#0d1b2a", fg="#a0b8d0",
            font=("Segoe UI", 9), anchor="w",
        )
        self._lbl_status.pack(fill="x", padx=16, pady=(10, 2))

        # Barra total
        self._pb_total = ttk.Progressbar(
            self, orient="horizontal", mode="determinate", length=448,
        )
        self._pb_total.pack(padx=16, pady=(0, 2))
        self._lbl_total = tk.Label(
            self, text="", bg="#0d1b2a", fg="#708090",
            font=("Segoe UI", 8), anchor="e",
        )
        self._lbl_total.pack(fill="x", padx=16)

        # Barra por arquivo
        self._pb_file = ttk.Progressbar(
            self, orient="horizontal", mode="determinate", length=448,
        )
        self._pb_file.pack(padx=16, pady=(2, 0))
        self._lbl_file = tk.Label(
            self, text="", bg="#0d1b2a", fg="#708090",
            font=("Segoe UI", 8), anchor="w",
        )
        self._lbl_file.pack(fill="x", padx=16)

    def _on_close(self) -> None:
        if self._thread.is_alive():
            messagebox.showinfo("Aguarde", "Atualização em andamento.")
        else:
            self.destroy()

    # ── Helpers de UI (thread-safe via after) ── #

    def _ui(self, fn, *a, **kw) -> None:
        self.after(0, lambda: fn(*a, **kw))

    def _status(self, txt: str) -> None:
        self._ui(self._lbl_status.config, text=txt)

    def _set_total(self, cur: int, total: int) -> None:
        pct = 0 if total == 0 else int(cur / total * 100)
        self._ui(self._pb_total.config,  maximum=max(total, 1), value=cur)
        self._ui(self._lbl_total.config, text=f"{pct}%")

    def _set_file(self, cur: int, total: int, name: str = "") -> None:
        pct = 0 if total == 0 else int(cur / total * 100)
        self._ui(self._pb_file.config,  maximum=max(total, 1), value=cur)
        label = f"{Path(name).name}  ({pct}%)" if name else ""
        self._ui(self._lbl_file.config, text=label)

    def _error(self, msg: str) -> None:
        self._ui(messagebox.showerror, "Erro", msg)
        self._ui(self.destroy)

    # ── HTTP ── #

    def _request(self, url: str) -> Request:
        return Request(url, headers={"User-Agent": "cofre-launcher/2.0"})

    def _get_json(self, url: str) -> dict:
        with urlopen(self._request(url), timeout=TIMEOUT_MANIFEST) as r:
            return json.loads(r.read().decode())

    def _download(self, url: str, dst: Path, size: int) -> Path:
        """Baixa url para um arquivo .tmp ao lado de dst e retorna o .tmp."""
        tmp = dst.with_suffix(dst.suffix + ".tmp")
        dst.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(self._request(url), timeout=TIMEOUT_DOWNLOAD) as resp:
            with tmp.open("wb") as fh:
                downloaded = 0
                while chunk := resp.read(256 * 1024):
                    fh.write(chunk)
                    downloaded += len(chunk)
                    self._set_file(downloaded, size, dst.name)
        return tmp

    # ── Lógica principal ── #

    def _run(self) -> None:
        root = app_dir()

        # 1. Manifesto
        self._status("Verificando atualizações...")
        try:
            manifest = self._get_json(MANIFEST_URL)
        except Exception:
            self._status("Sem conexão — abrindo versão atual.")
            time.sleep(1)
            self._launch()
            return

        base_url: str = manifest.get("base_url", "")
        files: dict   = manifest.get("files", {})

        # 2. Quais arquivos precisam ser atualizados?
        to_update: list[tuple[str, dict]] = []
        total_bytes = 0

        for rel, meta in files.items():
            if Path(rel).name in EXCLUDE:
                continue
            target = root / rel
            need = True
            if target.exists():
                try:
                    need = sha256_file(target) != meta["sha256"]
                except Exception:
                    need = True
            if need:
                to_update.append((rel, meta))
                total_bytes += int(meta.get("size", 0))

        if not to_update:
            self._status("Tudo atualizado!")
            time.sleep(0.4)
            self._launch()
            return

        # 3. Baixa todos os arquivos para .tmp (ainda não aplica)
        self._status(f"Baixando {len(to_update)} arquivo(s)...")
        self._set_total(0, total_bytes)
        downloaded_total = 0
        tmps: list[tuple[Path, Path]] = []   # (tmp, dst)

        for rel, meta in to_update:
            url  = build_url(base_url, rel)
            dst  = root / rel
            size = int(meta.get("size", 0))
            self._status(f"Baixando: {Path(rel).name}")

            try:
                tmp = self._download(url, dst, size)
            except Exception as exc:
                for t, _ in tmps:
                    t.unlink(missing_ok=True)
                self._error(f"Falha ao baixar {Path(rel).name}:\n{exc}")
                return

            # Verifica integridade antes de prosseguir
            if sha256_file(tmp) != meta["sha256"]:
                tmp.unlink(missing_ok=True)
                for t, _ in tmps:
                    t.unlink(missing_ok=True)
                self._error(
                    f"Falha de integridade em {Path(rel).name}.\n"
                    "Tente novamente."
                )
                return

            tmps.append((tmp, dst))
            downloaded_total += size
            self._set_total(downloaded_total, total_bytes)
            self._set_file(0, 1)

        # 4. Aplica atomicamente — só após todos os downloads validados
        self._status("Aplicando atualização...")
        for tmp, dst in tmps:
            try:
                atomic_replace(tmp, dst)
            except Exception as exc:
                self._error(f"Falha ao aplicar atualização:\n{exc}")
                return

        # 5. Grava version.txt com o SHA do manifesto para exibição no app
        try:
            ver_hash = sha256_file(root / "version.json")[:8] if (root / "version.json").exists() else "?"
            (root / "version.txt").write_text(ver_hash, encoding="utf-8")
        except Exception:
            pass

        self._status("Atualizado! Abrindo o Cofre...")
        time.sleep(0.5)
        self._launch()

    def _launch(self) -> None:
        try:
            exe = app_dir() / APP_EXE
            if not exe.exists():
                messagebox.showerror(
                    "Erro",
                    f"{APP_EXE} não encontrado em:\n{app_dir()}\n\n"
                    "Aguarde o download completo na primeira execução.",
                )
                return
            subprocess.Popen([str(exe)], cwd=str(app_dir()))
        except Exception as exc:
            messagebox.showerror("Erro", f"Não foi possível abrir o programa:\n{exc}")
        finally:
            self.after(0, self.destroy)


# ── Entry point ───────────────────────────────────────────────────────────── #

if __name__ == "__main__":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    Launcher().mainloop()

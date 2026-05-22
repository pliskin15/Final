"""
launcher.py — Cofre Launcher
============================
Verifica atualizações no GitHub, baixa os arquivos do projeto
e gera o executável via PyInstaller, tudo com interface gráfica.

CONFIGURAÇÃO (edite apenas estas 3 linhas):
  GITHUB_USER  = seu usuário GitHub
  GITHUB_REPO  = nome do repositório
  GITHUB_BRANCH = branch principal (geralmente "main" ou "master")
"""

import os
import sys
import json
import threading
import subprocess
import urllib.request
import urllib.error
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from datetime import datetime

# ─────────────────────────────────────────────────────────────────────────────
#  ★ CONFIGURE AQUI ★
# ─────────────────────────────────────────────────────────────────────────────
GITHUB_USER   = "pliskin15"       # ← troque pelo seu usuário GitHub
GITHUB_REPO   = "Final"   # ← troque pelo nome do repo
GITHUB_BRANCH = "main"              # ← "main" ou "master"
# ─────────────────────────────────────────────────────────────────────────────

RAW_BASE = f"https://raw.githubusercontent.com/{GITHUB_USER}/{GITHUB_REPO}/{GITHUB_BRANCH}"
VERSION_URL = f"{RAW_BASE}/version.json"

APP_DIR      = Path(os.path.dirname(os.path.abspath(__file__)))
LOCAL_VER    = APP_DIR / "version.json"
DIST_DIR     = APP_DIR / "dist"
BUILD_DIR    = APP_DIR / "build"


# ══════════════════════════════════════════════════════════════════════════════
#  Tema visual (igual ao programa principal)
# ══════════════════════════════════════════════════════════════════════════════

PRIMARY        = "#0f4571"
PRIMARY_HOVER  = "#145a8d"
BG_APP         = "#0b1724"
CARD_BG        = "#0f1e2d"
FG_TEXT        = "#e6eef5"
FG_MUTED       = "#b7c7d8"
GRID_LINE      = "#16354d"
ACCENT_GREEN   = "#1ca61c"
ACCENT_ORANGE  = "#ff8c00"
ACCENT_RED     = "#ff3b30"
ACCENT_YELLOW  = "#f0c040"


def _apply_theme(root):
    root.configure(bg=BG_APP)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure(".", background=BG_APP, foreground=FG_TEXT,
                    fieldbackground=CARD_BG, font=("Segoe UI", 10))
    style.configure("App.TFrame",  background=BG_APP)
    style.configure("Card.TFrame", background=CARD_BG)
    style.configure("TLabel",      background=BG_APP, foreground=FG_TEXT)
    style.configure("Muted.TLabel",background=BG_APP, foreground=FG_MUTED,
                    font=("Segoe UI", 9))

    style.configure("TButton", background="#14324a", foreground=FG_TEXT,
                    borderwidth=0, padding=(12, 8))
    style.map("TButton", background=[("active", "#1a4061"), ("disabled", "#0c1e2e")])

    style.configure("Primary.TButton", background=PRIMARY, foreground="white",
                    borderwidth=0, padding=(16, 10), font=("Segoe UI Semibold", 10))
    style.map("Primary.TButton",
              background=[("active", PRIMARY_HOVER), ("disabled", "#0c2236")])

    style.configure("Vertical.TScrollbar",
                    background="#0c2236", troughcolor="#0c2236",
                    bordercolor=GRID_LINE, arrowcolor=FG_TEXT)

    style.configure("TProgressbar",
                    troughcolor=CARD_BG,
                    background=PRIMARY,
                    borderwidth=0,
                    thickness=6)


# ══════════════════════════════════════════════════════════════════════════════
#  Helpers de versão e download
# ══════════════════════════════════════════════════════════════════════════════

def _fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "CofreLauncher/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def _download_file(url: str, dest: Path, on_progress=None) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "CofreLauncher/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        total = int(resp.getheader("Content-Length", 0))
        downloaded = 0
        chunk = 8192
        with open(dest, "wb") as f:
            while True:
                buf = resp.read(chunk)
                if not buf:
                    break
                f.write(buf)
                downloaded += len(buf)
                if on_progress and total:
                    on_progress(downloaded / total)


def _versao_local() -> str | None:
    if LOCAL_VER.exists():
        try:
            return json.loads(LOCAL_VER.read_text(encoding="utf-8")).get("version")
        except Exception:
            pass
    return None


def _versao_remota() -> tuple[str, dict]:
    info = _fetch_json(VERSION_URL)
    return info.get("version", "0.0.0"), info


# ══════════════════════════════════════════════════════════════════════════════
#  Janela principal
# ══════════════════════════════════════════════════════════════════════════════

class Launcher(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Cofre — Launcher")
        self.geometry("640x520")
        self.minsize(560, 460)
        self.resizable(True, True)
        _apply_theme(self)

        self._remote_info: dict = {}
        self._running = False

        self._build()
        self.after(200, self._verificar_versao)

    # ──────────────────────────────────────────────────────────────────── #
    #  Layout                                                               #
    # ──────────────────────────────────────────────────────────────────── #

    def _build(self):
        # Header
        header = tk.Frame(self, bg=PRIMARY)
        header.pack(fill="x")

        tk.Label(
            header,
            text="🔒  Cofre — Launcher & Atualizador",
            bg=PRIMARY, fg="white",
            font=("Segoe UI Semibold", 13),
            pady=14, padx=16, anchor="w",
        ).pack(fill="x")

        # Card de versão
        card = tk.Frame(self, bg=CARD_BG, pady=14, padx=16)
        card.pack(fill="x", padx=12, pady=(12, 0))

        row1 = tk.Frame(card, bg=CARD_BG)
        row1.pack(fill="x")

        self._lbl_local = tk.Label(
            row1, text="Versão local:  verificando…",
            bg=CARD_BG, fg=FG_MUTED, font=("Segoe UI", 10),
        )
        self._lbl_local.pack(side="left")

        self._lbl_remota = tk.Label(
            row1, text="",
            bg=CARD_BG, fg=FG_MUTED, font=("Segoe UI", 10),
        )
        self._lbl_remota.pack(side="right")

        self._lbl_status = tk.Label(
            card, text="",
            bg=CARD_BG, fg=ACCENT_YELLOW,
            font=("Segoe UI Semibold", 10),
        )
        self._lbl_status.pack(fill="x", pady=(6, 0))

        # Barra de progresso
        self._progress = ttk.Progressbar(self, style="TProgressbar", mode="determinate")
        self._progress.pack(fill="x", padx=12, pady=(8, 0))

        # Botões
        btn_frame = tk.Frame(self, bg=BG_APP)
        btn_frame.pack(fill="x", padx=12, pady=10)

        self._btn_atualizar = ttk.Button(
            btn_frame, text="⬇  Baixar e Atualizar",
            style="Primary.TButton",
            command=self._iniciar_atualizacao,
            state="disabled",
        )
        self._btn_atualizar.pack(side="left", padx=(0, 8))

        self._btn_build = ttk.Button(
            btn_frame, text="🔨  Gerar .exe (PyInstaller)",
            style="TButton",
            command=self._iniciar_build,
            state="disabled",
        )
        self._btn_build.pack(side="left", padx=(0, 8))

        self._btn_abrir = ttk.Button(
            btn_frame, text="▶  Abrir pasta dist/",
            style="TButton",
            command=self._abrir_dist,
            state="disabled",
        )
        self._btn_abrir.pack(side="left")

        tk.Frame(self, bg=GRID_LINE, height=1).pack(fill="x", padx=12)

        # Log
        log_label = tk.Frame(self, bg=BG_APP)
        log_label.pack(fill="x", padx=12, pady=(8, 2))
        tk.Label(log_label, text="Log", bg=BG_APP, fg=FG_MUTED,
                 font=("Segoe UI Semibold", 9)).pack(side="left")

        self._btn_limpar = tk.Button(
            log_label, text="limpar",
            bg=BG_APP, fg=FG_MUTED,
            relief="flat", bd=0, cursor="hand2",
            font=("Segoe UI", 8),
            command=self._limpar_log,
        )
        self._btn_limpar.pack(side="right")

        log_frame = ttk.Frame(self, style="App.TFrame")
        log_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self._log = tk.Text(
            log_frame,
            bg="#060f18", fg=FG_TEXT,
            font=("Consolas", 9),
            relief="flat", bd=0,
            wrap="word",
            state="disabled",
        )
        sb = ttk.Scrollbar(log_frame, orient="vertical",
                           command=self._log.yview,
                           style="Vertical.TScrollbar")
        self._log.configure(yscrollcommand=sb.set)
        self._log.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        # Tags de cor no log
        self._log.tag_configure("ok",   foreground=ACCENT_GREEN)
        self._log.tag_configure("erro", foreground=ACCENT_RED)
        self._log.tag_configure("info", foreground=FG_MUTED)
        self._log.tag_configure("warn", foreground=ACCENT_ORANGE)
        self._log.tag_configure("head", foreground=ACCENT_YELLOW,
                                font=("Consolas", 9, "bold"))

    # ──────────────────────────────────────────────────────────────────── #
    #  Log helpers                                                          #
    # ──────────────────────────────────────────────────────────────────── #

    def _log_write(self, msg: str, tag: str = "info"):
        ts = datetime.now().strftime("%H:%M:%S")
        self._log.configure(state="normal")
        self._log.insert("end", f"[{ts}]  {msg}\n", tag)
        self._log.see("end")
        self._log.configure(state="disabled")

    def _limpar_log(self):
        self._log.configure(state="normal")
        self._log.delete("1.0", "end")
        self._log.configure(state="disabled")

    # ──────────────────────────────────────────────────────────────────── #
    #  Verificação de versão                                                #
    # ──────────────────────────────────────────────────────────────────── #

    def _verificar_versao(self):
        local = _versao_local() or "não instalada"
        self._lbl_local.configure(text=f"Versão local:  {local}")
        self._log_write(f"Versão local: {local}", "info")
        self._log_write(f"Verificando versão remota em GitHub…", "info")

        def _tarefa():
            try:
                remota, info = _versao_remota()
                self._remote_info = info
                self.after(0, self._on_versao_obtida, local, remota, info)
            except Exception as exc:
                self.after(0, self._on_versao_erro, str(exc))

        threading.Thread(target=_tarefa, daemon=True).start()

    def _on_versao_obtida(self, local: str, remota: str, info: dict):
        self._lbl_remota.configure(text=f"Versão remota:  {remota}", fg=FG_TEXT)
        self._log_write(f"Versão remota: {remota}", "ok")

        notas = info.get("notas", "")
        if notas:
            self._log_write(f"Notas: {notas}", "info")

        precisa_atualizar = local != remota
        if precisa_atualizar:
            self._lbl_status.configure(
                text=f"⬇  Nova versão disponível: {remota}  (local: {local})",
                fg=ACCENT_YELLOW,
            )
            self._log_write("Atualização disponível!", "warn")
        else:
            self._lbl_status.configure(
                text="✔  Você já está na versão mais recente.",
                fg=ACCENT_GREEN,
            )
            self._log_write("Programa já está na versão mais recente.", "ok")

        self._btn_atualizar.configure(state="normal")
        self._btn_build.configure(state="normal")

        exe_path = DIST_DIR / info.get("exe_name", "Cofre") / (info.get("exe_name", "Cofre") + ".exe")
        if exe_path.exists():
            self._btn_abrir.configure(state="normal")

    def _on_versao_erro(self, msg: str):
        self._lbl_status.configure(text="⚠  Sem conexão com GitHub.", fg=ACCENT_ORANGE)
        self._lbl_remota.configure(text="Versão remota:  indisponível", fg=ACCENT_ORANGE)
        self._log_write(f"Erro ao verificar versão: {msg}", "erro")
        # Permite build offline se já tiver arquivos locais
        self._btn_build.configure(state="normal")

    # ──────────────────────────────────────────────────────────────────── #
    #  Atualização (download dos arquivos)                                  #
    # ──────────────────────────────────────────────────────────────────── #

    def _iniciar_atualizacao(self):
        if self._running:
            return
        self._running = True
        self._btn_atualizar.configure(state="disabled")
        self._btn_build.configure(state="disabled")
        threading.Thread(target=self._tarefa_atualizacao, daemon=True).start()

    def _tarefa_atualizacao(self):
        self.after(0, self._log_write, "═" * 50, "head")
        self.after(0, self._log_write, "INICIANDO DOWNLOAD DOS ARQUIVOS", "head")

        info = self._remote_info
        arquivos = info.get("arquivos", [])
        total = len(arquivos)
        erros = 0

        for i, nome in enumerate(arquivos, 1):
            url  = f"{RAW_BASE}/{nome}"
            dest = APP_DIR / nome

            dest.parent.mkdir(parents=True, exist_ok=True)

            self.after(0, self._log_write, f"[{i}/{total}] Baixando: {nome}…", "info")
            self.after(0, self._set_progress, (i - 1) / total * 100)

            try:
                _download_file(url, dest)
                self.after(0, self._log_write, f"  ✔ {nome}", "ok")
            except Exception as exc:
                self.after(0, self._log_write, f"  ✘ {nome}: {exc}", "erro")
                erros += 1

        # Salva version.json local
        try:
            LOCAL_VER.write_text(
                json.dumps(info, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            self.after(0, self._log_write, "✔ version.json atualizado.", "ok")
        except Exception as exc:
            self.after(0, self._log_write, f"⚠ Não salvou version.json: {exc}", "warn")

        self.after(0, self._set_progress, 100)

        if erros == 0:
            self.after(0, self._log_write, f"Download concluído! {total} arquivo(s) atualizados.", "ok")
            self.after(0, self._lbl_status.configure,
                       {"text": "✔  Download concluído! Pronto para gerar o .exe.", "fg": ACCENT_GREEN})
        else:
            self.after(0, self._log_write,
                       f"Download concluído com {erros} erro(s). Verifique o log.", "warn")

        self.after(0, self._btn_atualizar.configure, {"state": "normal"})
        self.after(0, self._btn_build.configure, {"state": "normal"})
        self._running = False

    # ──────────────────────────────────────────────────────────────────── #
    #  Build PyInstaller                                                    #
    # ──────────────────────────────────────────────────────────────────── #

    def _iniciar_build(self):
        if self._running:
            return

        info = self._remote_info or {}
        entrypoint = APP_DIR / info.get("entrypoint", "menu_principal.py")
        if not entrypoint.exists():
            messagebox.showerror(
                "Arquivo não encontrado",
                f"O arquivo principal não foi encontrado:\n{entrypoint}\n\n"
                "Faça o download antes de gerar o .exe.",
            )
            return

        self._running = True
        self._btn_atualizar.configure(state="disabled")
        self._btn_build.configure(state="disabled")
        threading.Thread(target=self._tarefa_build, daemon=True).start()

    def _tarefa_build(self):
        info      = self._remote_info or {}
        exe_name  = info.get("exe_name", "Cofre")
        entry     = str(APP_DIR / info.get("entrypoint", "menu_principal.py"))
        icone     = APP_DIR / info.get("icone", "cofre.ico")
        dados     = APP_DIR / "codigos_cofres.json"

        self.after(0, self._log_write, "═" * 50, "head")
        self.after(0, self._log_write, "INICIANDO BUILD PYINSTALLER", "head")
        self.after(0, self._set_progress, 0)

        cmd = [
            sys.executable, "-m", "PyInstaller",
            "--noconfirm",
            "--onedir",
            "--windowed",
            f"--name={exe_name}",
            f"--distpath={DIST_DIR}",
            f"--workpath={BUILD_DIR}",
            f"--specpath={APP_DIR}",
        ]

        if icone.exists():
            cmd += [f"--icon={icone}"]
            self.after(0, self._log_write, f"Ícone: {icone.name}", "info")
        else:
            self.after(0, self._log_write, f"⚠ Ícone {icone.name} não encontrado, build sem ícone.", "warn")

        if dados.exists():
            cmd += [f"--add-data={dados};."]
            self.after(0, self._log_write, "Incluindo codigos_cofres.json no bundle.", "info")

        # Hidden imports comuns do projeto
        hidden = [
            "supabase", "dotenv", "pandas", "openpyxl",
            "PIL", "tkinter", "json", "re",
        ]
        for h in hidden:
            cmd.append(f"--hidden-import={h}")

        cmd.append(entry)

        self.after(0, self._log_write,
                   f"Comando: {' '.join(cmd[-6:]) + ' …'}", "info")
        self.after(0, self._set_progress, 10)

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=str(APP_DIR),
            )

            # Transmite output linha a linha
            for line in proc.stdout:
                line = line.rstrip()
                if not line:
                    continue
                tag = "erro" if "ERROR" in line.upper() else \
                      "warn" if "WARNING" in line.upper() else "info"
                self.after(0, self._log_write, line, tag)

            proc.wait()
            self.after(0, self._set_progress, 100)

            if proc.returncode == 0:
                exe_path = DIST_DIR / exe_name / f"{exe_name}.exe"
                self.after(0, self._log_write,
                           f"✔ Build concluído com sucesso!", "ok")
                self.after(0, self._log_write,
                           f"  → {exe_path}", "ok")
                self.after(0, self._btn_abrir.configure, {"state": "normal"})
                self.after(0, self._lbl_status.configure,
                           {"text": f"✔  {exe_name}.exe gerado em dist/", "fg": ACCENT_GREEN})
            else:
                self.after(0, self._log_write,
                           f"✘ Build falhou (código {proc.returncode}). Veja o log acima.", "erro")
                self.after(0, self._lbl_status.configure,
                           {"text": "✘  Build falhou. Veja o log.", "fg": ACCENT_RED})

        except FileNotFoundError:
            self.after(0, self._log_write,
                       "✘ PyInstaller não encontrado. Instale com:  pip install pyinstaller", "erro")
        except Exception as exc:
            self.after(0, self._log_write, f"✘ Erro inesperado: {exc}", "erro")

        self.after(0, self._btn_atualizar.configure, {"state": "normal"})
        self.after(0, self._btn_build.configure, {"state": "normal"})
        self._running = False

    # ──────────────────────────────────────────────────────────────────── #
    #  Abrir pasta dist/                                                    #
    # ──────────────────────────────────────────────────────────────────── #

    def _abrir_dist(self):
        pasta = DIST_DIR
        if not pasta.exists():
            pasta = APP_DIR
        try:
            os.startfile(str(pasta))
        except Exception:
            subprocess.Popen(["explorer", str(pasta)])

    # ──────────────────────────────────────────────────────────────────── #
    #  Utilitários                                                          #
    # ──────────────────────────────────────────────────────────────────── #

    def _set_progress(self, value: float):
        self._progress["value"] = value


# ══════════════════════════════════════════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    app = Launcher()
    app.mainloop()

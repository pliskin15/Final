"""
menu_principal.py
Menu geral do sistema — ponto de entrada principal.
Ponto de entrada único do app — contém CofreApp e Conciliador.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import importlib
import traceback
import json
import os
from core import ui_theme as theme
from core.theme import (
    T, aplicar_estilos_ttk, botao_tema,
    registrar_callback, tema_atual,
)
from core.lojas import _open_lojas

# ══════════════════════════════════════════════════════════════════════════════
#  COFRE — lógica de mapeamento
# ══════════════════════════════════════════════════════════════════════════════

MAPA_JSON = os.path.join(os.path.dirname(__file__), "codigos_cofres.json")


def _carregar_mapa() -> dict:
    if os.path.exists(MAPA_JSON):
        with open(MAPA_JSON, encoding="utf-8") as f:
            return json.load(f)
    return {"lojas": [], "brinks_map": {}, "prossegur_map": {}}


# ══════════════════════════════════════════════════════════════════════════════
#  COFRE — Frame reutilizável (era _CofreFrame em menu_principal.py)
# ══════════════════════════════════════════════════════════════════════════════

class _CofreFrame(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=theme.BG_APP)

        try:
            from brinks.depositos import BrinksDepositos
            from brinks.creditos import BrinksCreditos
            from brinks.painel import BrinksPainel
            from prossegur.depositos import ProssegurDepositos
            from prossegur.creditos import ProssegurCreditos
            from prossegur.painel import ProssegurPainel
        except ImportError:
            BrinksDepositos = BrinksCreditos = BrinksPainel = None
            ProssegurDepositos = ProssegurCreditos = ProssegurPainel = None

        self._mods = {
            ("Prossegur", "Painel"):    ProssegurPainel,
            ("Prossegur", "Depósitos"): ProssegurDepositos,
            ("Prossegur", "Créditos"):  ProssegurCreditos,
            ("Brinks",    "Painel"):    BrinksPainel,
            ("Brinks",    "Depósitos"): BrinksDepositos,
            ("Brinks",    "Créditos"):  BrinksCreditos,
        }

        theme.apply_theme(master)
        self._build_ui()

    def _build_ui(self):
        toolbar = ttk.Frame(self, style="Toolbar.TFrame", height=52)
        toolbar.pack(fill="x", side="top")
        toolbar.pack_propagate(False)

        ttk.Label(toolbar, text="🏦 Cofre",
                  style="Toolbar.TLabel",
                  font=("Segoe UI Semibold", 14)).pack(side="left", padx=20, pady=10)
        ttk.Label(toolbar, text="v1.0", style="Toolbar.TLabel",
                  font=("Segoe UI", 10)).pack(side="right", padx=20)

        ttk.Separator(self, orient="horizontal").pack(fill="x")

        body = ttk.Frame(self, style="App.TFrame")
        body.pack(fill="both", expand=True)

        self._sidebar = ttk.Frame(body, style="Card.TFrame", width=220)
        self._sidebar.pack(fill="y", side="left")
        self._sidebar.pack_propagate(False)

        self._content = ttk.Frame(body, style="App.TFrame")
        self._content.pack(fill="both", expand=True, side="left")

        status_bar = ttk.Frame(self, style="Status.TFrame", height=26)
        status_bar.pack(fill="x", side="bottom")
        status_bar.pack_propagate(False)

        self._status_var = tk.StringVar(value="Pronto.")
        tk.Label(status_bar, textvariable=self._status_var,
                 bg="#0b1a29", fg=theme.FG_MUTED,
                 font=("Segoe UI", 9)).pack(side="left", padx=12, pady=4)

        self._active_btn = None
        self._home_btn   = None
        self._build_sidebar()
        self._go_home()

    def _build_sidebar(self):
        self._home_btn = self._nav_btn(
            self._sidebar, "🏠  Início", self._go_home,
            padx=10, pady=(10, 2), fill="x")

        ttk.Separator(self._sidebar, orient="horizontal").pack(
            fill="x", padx=16, pady=(10, 0))

        self._section_label(self._sidebar, "PROSSEGUR", padx=16, pady=(18, 4))
        for label, mod in [("📊  Painel", "Painel"),
                            ("💰  Depósitos", "Depósitos"),
                            ("📋  Créditos",  "Créditos")]:
            self._nav_btn(self._sidebar, label,
                          lambda m=mod: self._open_module("Prossegur", m),
                          padx=10, pady=2, fill="x")

        ttk.Separator(self._sidebar, orient="horizontal").pack(
            fill="x", padx=16, pady=14)

        self._section_label(self._sidebar, "BRINKS", padx=16, pady=(2, 4))
        for label, mod in [("📊  Painel", "Painel"),
                            ("💰  Depósitos", "Depósitos"),
                            ("📋  Créditos",  "Créditos")]:
            self._nav_btn(self._sidebar, label,
                          lambda m=mod: self._open_module("Brinks", m),
                          padx=10, pady=2, fill="x")

        spacer = ttk.Frame(self._sidebar, style="Card.TFrame")
        spacer.pack(fill="both", expand=True)

        ttk.Separator(self._sidebar, orient="horizontal").pack(fill="x", padx=16)

        self._nav_btn(self._sidebar, "📤  Exportar Mapeamento",
                      self._exportar_mapeamento,
                      padx=10, pady=(6, 2), fill="x")

    def _section_label(self, parent, text, **pack_opts):
        ttk.Label(parent, text=text,
                  background=theme.CARD_BG, foreground=theme.FG_MUTED,
                  font=("Segoe UI Semibold", 9)).pack(anchor="w", **pack_opts)

    def _nav_btn(self, parent, text, command, **pack_opts):
        btn = tk.Button(parent, text=text,
                        bg=theme.CARD_BG, fg=theme.FG_TEXT,
                        activebackground="#164a79", activeforeground="white",
                        relief="flat", bd=0, cursor="hand2",
                        anchor="w", padx=12, pady=7,
                        font=("Segoe UI", 11))
        btn.pack(**pack_opts)
        btn.configure(command=lambda b=btn, c=command: self._nav_click(b, c))
        btn.bind("<Enter>", lambda e, b=btn: self._btn_hover(b, True))
        btn.bind("<Leave>", lambda e, b=btn: self._btn_hover(b, False))
        return btn

    def _btn_hover(self, btn, entering):
        if btn is self._active_btn:
            return
        btn.configure(bg="#122538" if entering else theme.CARD_BG)

    def _nav_click(self, btn, command):
        if self._active_btn:
            self._active_btn.configure(bg=theme.CARD_BG, fg=theme.FG_TEXT)
        self._active_btn = btn
        if btn:
            btn.configure(bg=theme.PRIMARY, fg="white")
        command()

    def _clear_content(self):
        for w in self._content.winfo_children():
            w.destroy()

    def _go_home(self):
        if self._active_btn and self._active_btn is not self._home_btn:
            self._active_btn.configure(bg=theme.CARD_BG, fg=theme.FG_TEXT)
        self._active_btn = self._home_btn
        if self._home_btn:
            self._home_btn.configure(bg=theme.PRIMARY, fg="white")
        self._show_home()

    def _show_home(self):
        self._clear_content()
        self._status_var.set("Início")
        frame = ttk.Frame(self._content, style="App.TFrame")
        frame.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(frame, text="🏦", background=theme.BG_APP,
                  foreground=theme.FG_TEXT, font=("Segoe UI", 48)).pack()
        ttk.Label(frame, text="Cofre", style="Title.TLabel",
                  font=("Segoe UI", 22, "bold")).pack(pady=(8, 4))
        ttk.Label(frame, text="Selecione um módulo no menu lateral para começar.",
                  style="Muted.TLabel", font=("Segoe UI", 11)).pack()

    def _open_module(self, empresa: str, modulo: str):
        self._clear_content()
        self._status_var.set(f"{empresa}  ›  {modulo}")

        cor_empresa = theme.PRIMARY if empresa == "Prossegur" else "#b8860b"

        header = ttk.Frame(self._content, style="Card.TFrame")
        header.pack(fill="x")
        tk.Label(header, text=f"  {empresa}  ›  {modulo}",
                 bg=theme.CARD_BG, fg=theme.FG_TEXT,
                 font=("Segoe UI Semibold", 13), pady=12, anchor="w"
                 ).pack(fill="x", padx=8)
        tk.Frame(header, bg=cor_empresa, height=3).pack(fill="x")

        area = ttk.Frame(self._content, style="App.TFrame")
        area.pack(fill="both", expand=True)

        cls = self._mods.get((empresa, modulo))
        if cls:
            cls(area).pack(fill="both", expand=True)
            return

        ttk.Label(area, text=f"Módulo  {modulo}  —  {empresa}",
                  style="Muted.TLabel", font=("Segoe UI", 12)
                  ).place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(area, text="(implementação em breve)",
                  style="Muted.TLabel", font=("Segoe UI", 10)
                  ).place(relx=0.5, rely=0.56, anchor="center")

    def _exportar_mapeamento(self):
        xlsx_path = filedialog.askopenfilename(
            title="Selecionar planilha de cofres",
            filetypes=[("Excel", "*.xlsx *.xls"), ("Todos", "*.*")])
        if not xlsx_path:
            return
        try:
            import pandas as pd
            df = pd.read_excel(xlsx_path, dtype=str)
            df.columns = [c.strip() for c in df.columns]
            required = {"UF", "LOJA", "NOME", "COFRE"}
            missing = required - set(df.columns)
            if missing:
                messagebox.showerror(
                    "Colunas não encontradas",
                    f"A planilha não contém: {', '.join(missing)}\n"
                    f"Colunas encontradas: {', '.join(df.columns)}")
                return
            lojas, brinks_map, prossegur_map = [], {}, {}
            for _, row in df.iterrows():
                uf    = str(row["UF"]).strip()
                loja  = str(row["LOJA"]).strip()
                nome  = str(row["NOME"]).strip()
                cofre = str(row["COFRE"]).strip()
                lojas.append({"uf": uf, "loja": loja, "nome": nome, "cofre": cofre})
                brinks_map[cofre] = loja
                prossegur_map.setdefault(nome, [])
                if loja not in prossegur_map[nome]:
                    prossegur_map[nome].append(loja)
            output = {"lojas": lojas, "brinks_map": brinks_map, "prossegur_map": prossegur_map}
            with open(MAPA_JSON, "w", encoding="utf-8") as f:
                json.dump(output, f, ensure_ascii=False, indent=2)
            self._status_var.set(
                f"Mapeamento exportado  —  {len(lojas)} lojas  "
                f"({len(brinks_map)} cofres Brinks, {len(prossegur_map)} nomes Prossegur)")
            messagebox.showinfo(
                "Exportação concluída",
                f"JSON gerado com sucesso!\n\n"
                f"  Lojas:            {len(lojas)}\n"
                f"  Cofres Brinks:    {len(brinks_map)}\n"
                f"  Nomes Prossegur:  {len(prossegur_map)}\n\n"
                f"Arquivo: {MAPA_JSON}")
        except Exception as exc:
            messagebox.showerror("Erro na exportação", str(exc))


# ══════════════════════════════════════════════════════════════════════════════
#  CONCILIADOR — cards
# ══════════════════════════════════════════════════════════════════════════════

_MODULOS_CONCILIADOR = [
    {
        "titulo":     "Conciliação Cartões",
        "subtitulo":  "Débito / Crédito — Getnet",
        "icone":      "💳",
        "modulo":     "conciliacao.cartao",
        "funcao":     "Conciliacao_Cartao",
        "cor_acento": "AZUL",
    },
    {
        "titulo":     "Conciliação PIX Maquineta",
        "subtitulo":  "PIX via terminal Getnet",
        "icone":      "📲",
        "modulo":     "conciliacao.pix_maquineta",
        "funcao":     "Conciliacao_PixMaquineta",
        "cor_acento": "VERDE",
    },
    {
        "titulo":     "Conciliação PIX QrCode",
        "subtitulo":  "PIX via QrCode",
        "icone":      "📲",
        "modulo":     "conciliacao.pix_qrcode",
        "funcao":     "Conciliacao_Pix",
        "cor_acento": "AMARELO",
    },
]


def _abrir_modulo_conciliador(mod_info: dict, master: tk.Tk) -> None:
    nome_mod  = mod_info["modulo"]
    nome_func = mod_info["funcao"]
    import sys
    import importlib
    from pathlib import Path

    # ─── Garante que a pasta do .exe esteja no sys.path ───
    base = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent
    if str(base) not in sys.path:
        sys.path.insert(0, str(base))
    try:
        mod  = importlib.import_module(nome_mod)
        func = getattr(mod, nome_func)
        func(master)
    except ModuleNotFoundError:
        messagebox.showerror(
            "Módulo não encontrado",
            f"O arquivo '{nome_mod}.py' não foi encontrado.")
    except AttributeError:
        messagebox.showerror(
            "Função não encontrada",
            f"A função '{nome_func}' não existe em '{nome_mod}.py'.")
    except Exception:
        messagebox.showerror(
            "Erro ao abrir módulo",
            f"Ocorreu um erro ao abrir '{mod_info['titulo']}':\n\n"
            + traceback.format_exc())


class _CardModulo(tk.Frame):
    def __init__(self, parent, mod_info: dict, master_root: tk.Tk, **kwargs):
        super().__init__(parent, **kwargs)
        self._mod      = mod_info
        self._win_root = master_root
        self._build()
        self._bind_hover()

    def _build(self):
        self.config(bg=T("PAINEL"), relief="flat", bd=0,
                    padx=16, pady=14, cursor="hand2")

        topo = tk.Frame(self, bg=T("PAINEL"))
        topo.pack(fill="x")

        tk.Label(topo, text=self._mod["icone"], font=("Segoe UI", 22),
                 bg=T("PAINEL"), fg=T(self._mod["cor_acento"])
                 ).pack(side="left", padx=(0, 10))

        titulo_frame = tk.Frame(topo, bg=T("PAINEL"))
        titulo_frame.pack(side="left", fill="x", expand=True)

        tk.Label(titulo_frame, text=self._mod["titulo"],
                 font=("Segoe UI", 11, "bold"),
                 bg=T("PAINEL"), fg=T("ACENTO"), anchor="w").pack(fill="x")

        tk.Label(titulo_frame, text=self._mod["subtitulo"],
                 font=("Segoe UI", 8),
                 bg=T("PAINEL"), fg=T("TEXTO_SEC"), anchor="w").pack(fill="x")

        sep = tk.Frame(self, bg=T(self._mod["cor_acento"]), height=2)
        sep.pack(fill="x", pady=(10, 0))

        self._todos = ([self, topo, titulo_frame, sep]
                       + list(topo.winfo_children())
                       + list(titulo_frame.winfo_children()))

    def _bind_hover(self):
        for w in self._todos:
            w.bind("<Enter>",    self._on_enter)
            w.bind("<Leave>",    self._on_leave)
            w.bind("<Button-1>", self._on_click)

    def _on_enter(self, _e=None):
        for w in self._todos:
            try: w.config(bg=T("BORDA"))
            except Exception: pass

    def _on_leave(self, _e=None):
        for w in self._todos:
            try: w.config(bg=T("PAINEL"))
            except Exception: pass

    def _on_click(self, _e=None):
        _abrir_modulo_conciliador(self._mod, self._win_root)

    def reaplicar_tema(self):
        for child in self.winfo_children():
            child.destroy()
        self._build()
        self._bind_hover()
        self.config(bg=T("PAINEL"))


class _ConciliadorFrame:
    def __init__(self, root: tk.Tk):
        self._win    = root
        self._cards  = []
        self._style  = ttk.Style(root)

        self._win.title("")
        self._win.geometry("560x440")
        self._win.resizable(False, False)
        self._win.configure(bg=T("BG"))

        self._win.update_idletasks()
        w, h = self._win.winfo_width(), self._win.winfo_height()
        x = (self._win.winfo_screenwidth()  - w) // 2
        y = (self._win.winfo_screenheight() - h) // 2
        self._win.geometry(f"+{x}+{y}")

        self._build()
        registrar_callback(self._reaplicar_tema)
        aplicar_estilos_ttk(self._style)

    def _build(self):
        self._topbar = tk.Frame(self._win, bg=T("PAINEL"), pady=10)
        self._topbar.pack(fill="x")

        tk.Label(self._topbar, text="Conciliador",
                 font=("Segoe UI", 13, "bold"),
                 bg=T("PAINEL"), fg=T("ACENTO")).pack(side="left", padx=16)

        self._btn_tema = botao_tema(self._topbar)
        self._btn_tema.pack(side="right", padx=12)

        self._lbl_sub = tk.Label(self._win,
                                 text="Selecione uma conciliação para abrir",
                                 font=("Segoe UI", 9),
                                 bg=T("BG"), fg=T("TEXTO_SEC"))
        self._lbl_sub.pack(pady=(14, 6))

        self._frame_cards = tk.Frame(self._win, bg=T("BG"))
        self._frame_cards.pack(fill="both", expand=True, padx=24, pady=6)

        self._montar_cards()

        self._rodape = tk.Frame(self._win, bg=T("PAINEL"), pady=6)
        self._rodape.pack(fill="x", side="bottom")

        self._lbl_rodape = tk.Label(self._rodape, text="v.1.0",
                                    font=("Segoe UI", 7),
                                    bg=T("PAINEL"), fg=T("TEXTO_SEC"))
        self._lbl_rodape.pack()

    def _montar_cards(self):
        for child in self._frame_cards.winfo_children():
            child.destroy()
        self._cards.clear()
        for mod in _MODULOS_CONCILIADOR:
            card = _CardModulo(self._frame_cards, mod_info=mod,
                               master_root=self._win)
            card.pack(fill="x", pady=5)
            self._cards.append(card)

    def _reaplicar_tema(self):
        aplicar_estilos_ttk(self._style)
        self._win.configure(bg=T("BG"))
        self._topbar.config(bg=T("PAINEL"))
        for w in self._topbar.winfo_children():
            try: w.config(bg=T("PAINEL"), fg=T("ACENTO"))
            except Exception: pass
        try: self._btn_tema.config(bg=T("BORDA"), fg=T("TEXTO"))
        except Exception: pass
        self._lbl_sub.config(bg=T("BG"), fg=T("TEXTO_SEC"))
        self._frame_cards.config(bg=T("BG"))
        self._rodape.config(bg=T("PAINEL"))
        self._lbl_rodape.config(bg=T("PAINEL"), fg=T("TEXTO_SEC"))
        for card in self._cards:
            card.reaplicar_tema()


# ══════════════════════════════════════════════════════════════════════════════
#  Factories para o MenuPrincipal
# ══════════════════════════════════════════════════════════════════════════════

def _open_cofre(root: tk.Tk, on_close):
    win = tk.Toplevel(root)
    win.title("")
    win.geometry("960x600")
    win.minsize(800, 520)
    win.resizable(True, True)
    win.configure(bg=theme.BG_APP)
    theme.apply_theme(win)

    app_frame = _CofreFrame(win)
    app_frame.pack(fill="both", expand=True)

    win.update_idletasks()
    w, h = win.winfo_width(), win.winfo_height()
    x = (win.winfo_screenwidth()  - w) // 2
    y = (win.winfo_screenheight() - h) // 2
    win.geometry(f"{w}x{h}+{x}+{y}")

    win.protocol("WM_DELETE_WINDOW", lambda: on_close(win))
    return win


def _open_conciliador(root: tk.Tk, on_close):
    win = tk.Toplevel(root)
    win.title("Conciliador")
    _ConciliadorFrame(win)

    win.update_idletasks()
    w, h = win.winfo_width(), win.winfo_height()
    x = (win.winfo_screenwidth()  - w) // 2
    y = (win.winfo_screenheight() - h) // 2
    win.geometry(f"{w}x{h}+{x}+{y}")

    win.protocol("WM_DELETE_WINDOW", lambda: on_close(win))
    return win


MODULES = [
    {
        "emoji":    "🏦",
        "title":    "Cofre",
        "subtitle": "Painel do Cofre - Prossegur e Brinks",
        "factory":  _open_cofre,
    },
    {
        "emoji":    "🏪",
        "title":    "Vendas GOODCARD",
        "subtitle": "Conciliador para as vendas GOODCARD",
        "factory":  _open_lojas,
    },
    {
        "emoji":    "💳",
        "title":    "Conciliador",
        "subtitle": "Conciliação para as vendas GETNET e PIX QRS",
        "factory":  _open_conciliador,
    },
]


# ══════════════════════════════════════════════════════════════════════════════
#  MENU PRINCIPAL — janela raiz
# ══════════════════════════════════════════════════════════════════════════════

class MenuPrincipal(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("")
        self.geometry("720x480")
        self.minsize(600, 400)
        self.resizable(True, True)

        self.palette = theme.apply_theme(self)
        self._build_ui()
        self._center()

    def _build_ui(self):
        toolbar = ttk.Frame(self, style="Toolbar.TFrame", height=56)
        toolbar.pack(fill="x", side="top")
        toolbar.pack_propagate(False)

        ttk.Label(toolbar, text="⚙️  Menu Principal",
                  style="Toolbar.TLabel",
                  font=("Segoe UI Semibold", 15)).pack(side="left", padx=20, pady=12)
        ttk.Label(toolbar, text="v1.0", style="Toolbar.TLabel",
                  font=("Segoe UI", 10)).pack(side="right", padx=20)

        ttk.Separator(self, orient="horizontal").pack(fill="x")

        body = ttk.Frame(self, style="App.TFrame")
        body.pack(fill="both", expand=True, padx=32, pady=24)

        ttk.Label(body, text="Selecione um módulo para abrir:",
                  style="Muted.TLabel",
                  font=("Segoe UI", 11)).pack(anchor="w", pady=(0, 16))

        grid = ttk.Frame(body, style="App.TFrame")
        grid.pack(fill="both", expand=True)

        cols = 3
        for i, mod in enumerate(MODULES):
            row, col = divmod(i, cols)
            card = self._make_card(grid, mod)
            card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")

        for c in range(cols):
            grid.columnconfigure(c, weight=1)

        status = ttk.Frame(self, style="Status.TFrame", height=26)
        status.pack(fill="x", side="bottom")
        status.pack_propagate(False)

        self._status_var = tk.StringVar(value="Pronto.")
        tk.Label(status, textvariable=self._status_var,
                 bg="#0b1a29", fg=theme.FG_MUTED,
                 font=("Segoe UI", 9)).pack(side="left", padx=12, pady=4)

    def _make_card(self, parent, mod: dict) -> tk.Frame:
        card  = tk.Frame(parent, bg=theme.CARD_BG, cursor="hand2",
                         relief="flat", bd=0)
        tk.Frame(card, bg=theme.PRIMARY, height=3).pack(fill="x")

        inner = tk.Frame(card, bg=theme.CARD_BG, padx=18, pady=14)
        inner.pack(fill="both", expand=True)

        tk.Label(inner, text=mod["emoji"], bg=theme.CARD_BG, fg=theme.FG_TEXT,
                 font=("Segoe UI", 28)).pack(anchor="w")
        tk.Label(inner, text=mod["title"], bg=theme.CARD_BG, fg=theme.FG_TEXT,
                 font=("Segoe UI Semibold", 12), wraplength=180,
                 justify="left").pack(anchor="w", pady=(6, 2))
        tk.Label(inner, text=mod["subtitle"], bg=theme.CARD_BG, fg=theme.FG_MUTED,
                 font=("Segoe UI", 9), wraplength=180,
                 justify="left").pack(anchor="w")

        def _enter(e, c=card, i=inner):
            for w in [c, i] + list(i.winfo_children()):
                try: w.configure(bg="#122538")
                except Exception: pass

        def _leave(e, c=card, i=inner):
            for w in [c, i] + list(i.winfo_children()):
                try: w.configure(bg=theme.CARD_BG)
                except Exception: pass

        def _click(e=None, m=mod):
            self._launch(m)

        for w in [card, inner] + list(inner.winfo_children()):
            w.bind("<Enter>",    _enter)
            w.bind("<Leave>",    _leave)
            w.bind("<Button-1>", _click)

        return card

    def _launch(self, mod: dict):
        self._status_var.set(f"Abrindo  {mod['title']}…")
        self.withdraw()

        def on_close(win: tk.Toplevel):
            win.destroy()
            self.deiconify()
            self._status_var.set("Pronto.")

        win = mod["factory"](self, on_close)
        win.protocol("WM_DELETE_WINDOW", lambda w=win: on_close(w))

    def _center(self):
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        x = (self.winfo_screenwidth()  - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")


if __name__ == "__main__":
    app = MenuPrincipal()
    app.mainloop()
"""
theme.py
────────
Sistema de tema unificado do Cofre.

Absorve ui_theme.py — todos os módulos devem importar apenas este arquivo.
Para retrocompatibilidade, ui_theme.py agora é um shim que re-exporta daqui.

Duas camadas de cor coexistem:
  • Constantes fixas (PRIMARY, BG_APP, CARD_BG …)  — usadas pelos módulos
    Brinks, Prossegur e Depósitos, que têm layout estático.
  • Paleta dinâmica via T("CHAVE")  — usada pelos menus e conciliações,
    que suportam troca de tema em tempo de execução.
"""

import tkinter as tk
from tkinter import ttk


# ══════════════════════════════════════════════════════════════════════════════
#  1. CONSTANTES FIXAS  (antigas ui_theme.py)
#     Usadas como:  theme.PRIMARY, theme.BG_APP, theme.CARD_BG …
# ══════════════════════════════════════════════════════════════════════════════

PRIMARY        = "#0f4571"
PRIMARY_HOVER  = "#145a8d"
PRIMARY_ACTIVE = "#0c3656"

BG_APP    = "#0b1724"
CARD_BG   = "#0f1e2d"
FG_TEXT   = "#e6eef5"
FG_MUTED  = "#b7c7d8"
GRID_LINE = "#16354d"

ACCENT_GREEN  = "#1ca61c"
ACCENT_ORANGE = "#ff8c00"
ACCENT_RED    = "#ff3b30"

FONT_BASE  = ("Segoe UI", 12)
FONT_SEMI  = ("Segoe UI Semibold", 12)
FONT_TITLE = ("Segoe UI", 16, "bold")


def apply_theme(root) -> dict:
    """
    Aplica o tema escuro fixo a uma janela Toplevel ou Tk.
    Retorna a paleta de cores para uso direto (ex.: self.palette = apply_theme(self)).
    """
    root.configure(bg=BG_APP)

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure(
        ".", background=BG_APP, foreground=FG_TEXT,
        fieldbackground=CARD_BG, font=FONT_BASE,
    )

    # Frames
    style.configure("App.TFrame",     background=BG_APP)
    style.configure("Card.TFrame",    background=CARD_BG)
    style.configure("Toolbar.TFrame", background=PRIMARY)
    style.configure("Status.TFrame",  background="#0b1a29")

    # Labels
    style.configure("TLabel",         background=BG_APP, foreground=FG_TEXT,  font=FONT_BASE)
    style.configure("Muted.TLabel",   background=BG_APP, foreground=FG_MUTED)
    style.configure("Section.TLabel", background=BG_APP, foreground=FG_TEXT,  font=FONT_SEMI)
    style.configure("Toolbar.TLabel", background=PRIMARY, foreground="white",
                    font=("Segoe UI Semibold", 11))
    style.configure("Title.TLabel",   background=BG_APP, foreground=FG_TEXT,  font=FONT_TITLE)

    # Buttons
    style.configure("TButton",
                    background="#14324a", foreground=FG_TEXT,
                    borderwidth=0, padding=(12, 8))
    style.map("TButton",
              background=[("active", "#1a4061"), ("pressed", "#173853")])

    style.configure("Primary.TButton",
                    background=PRIMARY, foreground="white",
                    borderwidth=0, padding=(14, 8))
    style.map("Primary.TButton",
              background=[("active", PRIMARY_HOVER), ("pressed", PRIMARY_ACTIVE)])

    style.configure("Ghost.TButton",
                    background=BG_APP, foreground=FG_TEXT,
                    borderwidth=0, padding=(8, 6))
    style.map("Ghost.TButton",
              background=[("active", "#0e2133")])

    # Combobox
    style.configure("TCombobox",
                    fieldbackground=CARD_BG, background=CARD_BG,
                    foreground=FG_TEXT, arrowcolor=FG_TEXT, bordercolor=PRIMARY)
    style.map("TCombobox",
              fieldbackground=[("readonly", CARD_BG), ("focus", "#122538")],
              bordercolor=[("focus", PRIMARY)],
              arrowcolor=[("active", "white")])

    # Treeview
    style.configure("Treeview",
                    background=CARD_BG, fieldbackground=CARD_BG,
                    foreground=FG_TEXT, bordercolor=GRID_LINE,
                    lightcolor=GRID_LINE, darkcolor=GRID_LINE, rowheight=30)
    style.configure("Treeview.Heading",
                    background=PRIMARY, foreground="white",
                    borderwidth=0, relief="flat")
    style.map("Treeview",
              background=[("selected", "#164a79")],
              foreground=[("selected", "white")])

    # Scrollbar
    style.configure("Vertical.TScrollbar",
                    background="#0c2236", troughcolor="#0c2236",
                    bordercolor=GRID_LINE, arrowcolor=FG_TEXT)
    style.map("Vertical.TScrollbar",
              background=[("active", "#12304a")])

    # Separator
    style.configure("TSeparator", background=GRID_LINE)

    return {
        "PRIMARY":   PRIMARY,
        "BG_APP":    BG_APP,
        "CARD_BG":   CARD_BG,
        "FG_TEXT":   FG_TEXT,
        "FG_MUTED":  FG_MUTED,
        "GRID_LINE": GRID_LINE,
        "GREEN":     ACCENT_GREEN,
        "ORANGE":    ACCENT_ORANGE,
        "RED":       ACCENT_RED,
    }


# ══════════════════════════════════════════════════════════════════════════════
#  2. PALETA DINÂMICA  (antigas theme.py)
#     Usadas como:  T("BG"), T("ACENTO"), alternar_tema(), botao_tema() …
# ══════════════════════════════════════════════════════════════════════════════

_TEMAS: dict[str, dict[str, str]] = {
    "original": {
        "BG":        "#0906bb",
        "PAINEL":    "#0b2cc2",
        "BORDA":     "#3a3a5c",
        "ACENTO":    "#e0e0f0",
        "ACENTO2":   "#0906bb",
        "TEXTO":     "#e0e0f0",
        "TEXTO_SEC": "#6d6d6d",
        "VERDE":     "#2ecc71",
        "AMARELO":   "#f39c12",
        "VERMELHO":  "#e74c3c",
        "CINZA":     "#7f8c8d",
        "AZUL":      "#3498db",
        "LARANJA":   "#e67e22",
        "ROXO":      "#ffffff",
        "TAG_CONCILIADO_BG": "#1a3a2a",
        "TAG_CONCILIADO_FG": "#2ecc71",
        "TAG_PARCIAL_BG":    "#3a3010",
        "TAG_PARCIAL_FG":    "#f39c12",
        "TAG_PENDENTE_BG":   "#3a1010",
        "TAG_PENDENTE_FG":   "#e74c3c",
        "TAG_IGNORADO_BG":   "#2a2a2a",
        "TAG_IGNORADO_FG":   "#7f8c8d",
        "TAG_SEL_BG":        "#1a1a5e",
        "TAG_SEL_FG":        "#ffffff",
        "TAG_ZEBRA_BG":      "#252535",
    },
    "escuro": {
        "BG":        "#0a0a0a",
        "PAINEL":    "#141414",
        "BORDA":     "#2a2a2a",
        "ACENTO":    "#ffffff",
        "ACENTO2":   "#bbbbbb",
        "TEXTO":     "#e8e8e8",
        "TEXTO_SEC": "#888888",
        "VERDE":     "#2ecc71",
        "AMARELO":   "#f39c12",
        "VERMELHO":  "#e74c3c",
        "CINZA":     "#666666",
        "AZUL":      "#5dade2",
        "LARANJA":   "#e67e22",
        "ROXO":      "#af7ac5",
        "TAG_CONCILIADO_BG": "#0d2118",
        "TAG_CONCILIADO_FG": "#2ecc71",
        "TAG_PARCIAL_BG":    "#1e1a00",
        "TAG_PARCIAL_FG":    "#f39c12",
        "TAG_PENDENTE_BG":   "#1e0808",
        "TAG_PENDENTE_FG":   "#e74c3c",
        "TAG_IGNORADO_BG":   "#161616",
        "TAG_IGNORADO_FG":   "#666666",
        "TAG_SEL_BG":        "#0d0d3a",
        "TAG_SEL_FG":        "#ffffff",
        "TAG_ZEBRA_BG":      "#111111",
    },
    "claro": {
        "BG":        "#f5f5f5",
        "PAINEL":    "#ffffff",
        "BORDA":     "#cccccc",
        "ACENTO":    "#4a3bbf",
        "ACENTO2":   "#6c5ce7",
        "TEXTO":     "#1a1a2e",
        "TEXTO_SEC": "#555577",
        "VERDE":     "#1a8a4a",
        "AMARELO":   "#c07a00",
        "VERMELHO":  "#c0392b",
        "CINZA":     "#6c7a7d",
        "AZUL":      "#1d6fa4",
        "LARANJA":   "#b85c00",
        "ROXO":      "#7d3c98",
        "TAG_CONCILIADO_BG": "#d5f5e3",
        "TAG_CONCILIADO_FG": "#1a6a35",
        "TAG_PARCIAL_BG":    "#fef9e7",
        "TAG_PARCIAL_FG":    "#7d5a00",
        "TAG_PENDENTE_BG":   "#fdedec",
        "TAG_PENDENTE_FG":   "#922b21",
        "TAG_IGNORADO_BG":   "#eaeaea",
        "TAG_IGNORADO_FG":   "#555555",
        "TAG_SEL_BG":        "#d2d8f7",
        "TAG_SEL_FG":        "#1a1a2e",
        "TAG_ZEBRA_BG":      "#eeeeee",
    },
}

_tema_atual    = "original"
_ORDEM_TEMAS   = ["original", "escuro", "claro"]
_ICONES_TEMA   = {"original": "🟣", "escuro": "⚫", "claro": "⚪"}
_NOMES_TEMA    = {"original": "Original", "escuro": "Escuro", "claro": "Claro"}
_callbacks_registrados: list = []


def T(chave: str) -> str:
    """Retorna a cor da chave no tema atual."""
    return _TEMAS[_tema_atual][chave]


def tema_atual() -> str:
    """Retorna o nome do tema ativo ('original', 'escuro' ou 'claro')."""
    return _tema_atual


def aplicar_estilos_ttk(style: ttk.Style) -> None:
    """Aplica os estilos ttk da paleta dinâmica (menus e conciliações)."""
    style.theme_use("clam")
    style.configure(
        "Treeview",
        background=T("BG"),
        fieldbackground=T("BG"),
        foreground=T("TEXTO"),
        rowheight=22,
        font=("Segoe UI", 8),
    )
    style.configure(
        "Treeview.Heading",
        background=T("PAINEL"),
        foreground=T("ACENTO"),
        font=("Segoe UI", 8, "bold"),
        relief="flat",
    )
    style.map("Treeview", background=[("selected", T("ACENTO2"))])
    style.configure(
        "TScrollbar",
        background=T("PAINEL"),
        troughcolor=T("BG"),
        arrowcolor=T("TEXTO_SEC"),
    )
    style.configure(
        "TCombobox",
        fieldbackground=T("BG"),
        background=T("BG"),
        foreground=T("TEXTO"),
    )


def aplicar_tags_tree(tree: ttk.Treeview) -> None:
    """Configura as tags de cor nas Treeviews da paleta dinâmica."""
    tree.tag_configure("conciliado",
                       background=T("TAG_CONCILIADO_BG"),
                       foreground=T("TAG_CONCILIADO_FG"))
    tree.tag_configure("parcial",
                       background=T("TAG_PARCIAL_BG"),
                       foreground=T("TAG_PARCIAL_FG"))
    tree.tag_configure("pendente",
                       background=T("TAG_PENDENTE_BG"),
                       foreground=T("TAG_PENDENTE_FG"))
    tree.tag_configure("ignorado",
                       background=T("TAG_IGNORADO_BG"),
                       foreground=T("TAG_IGNORADO_FG"))
    tree.tag_configure("selecionado",
                       background=T("TAG_SEL_BG"),
                       foreground=T("TAG_SEL_FG"))
    tree.tag_configure("zebra",
                       background=T("TAG_ZEBRA_BG"))


def registrar_callback(fn) -> None:
    """Registra função a ser chamada após cada troca de tema."""
    if fn not in _callbacks_registrados:
        _callbacks_registrados.append(fn)


def alternar_tema() -> str:
    """Avança para o próximo tema e dispara todos os callbacks registrados."""
    global _tema_atual
    idx = _ORDEM_TEMAS.index(_tema_atual)
    _tema_atual = _ORDEM_TEMAS[(idx + 1) % len(_ORDEM_TEMAS)]
    for fn in list(_callbacks_registrados):
        try:
            fn()
        except Exception as e:
            print(f"[theme] callback error: {e}")
    return _tema_atual


def botao_tema(parent: tk.Widget, callback=None) -> tk.Button:
    """Cria e retorna o botão de alternância de tema."""
    btn = tk.Button(
        parent,
        text=_label_tema(),
        bg=T("BORDA"),
        fg=T("TEXTO"),
        font=("Segoe UI", 9, "bold"),
        relief="flat",
        padx=10,
        pady=6,
        cursor="hand2",
    )

    def _trocar():
        alternar_tema()
        btn.config(text=_label_tema(), bg=T("BORDA"), fg=T("TEXTO"))
        if callback:
            callback()

    btn.config(command=_trocar)
    return btn


def _label_tema() -> str:
    proximo = _ORDEM_TEMAS[(_ORDEM_TEMAS.index(_tema_atual) + 1) % len(_ORDEM_TEMAS)]
    return f"{_ICONES_TEMA[proximo]} {_NOMES_TEMA[proximo]}"


def recolorir_widget(widget: tk.Widget,
                     bg_key: str = "BG",
                     fg_key: str = "TEXTO") -> None:
    """Reaplica cores de tema a um widget e todos os seus filhos recursivamente."""
    try:
        widget.config(bg=T(bg_key))
    except Exception:
        pass
    try:
        widget.config(fg=T(fg_key))
    except Exception:
        pass
    for child in widget.winfo_children():
        recolorir_widget(child, bg_key, fg_key)

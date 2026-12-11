# ------------------------------------------------------------------
"""Centralized Visual Theme Configuration for Crazyflow Application."""
# ------------------------------------------------------------------
# --------------------------Color Palette---------------------------
COLORS = {
    "background": "#20242C",
    "secondary": "#343B46",
    "border": "#505866",
    "primary": "#2878D0",
    "primary_hover": "#4095ED",
    "primary_pressed": "#1D5FA8",
    "text": "#FFFFFF",
    "muted": "#9CA8B8",
    "footer": "#7F8A99",
}
# ----------------------------Typography----------------------------
FONTS = {
    "default": 14,
    "heading": 28,
    "subtitle": 12,
    "footer": 11,
}
# ------------------------------------------------------------------
# --------------------------QT Main Window--------------------------
MAIN_WINDOW_STYLE = f"""
    QWidget{{
        background-color: {COLORS["background"]};
        color: {COLORS["text"]};
        font-size: {FONTS["default"]}px;
    }}
"""
# -----------------------------QT Labels----------------------------
TITLE_STYLE = f"""
    font-size: {FONTS["heading"]}px;
    font-weight: bold;
    padding: 10px;
"""

SUBTITLE_STYLE = f"""
    color: {COLORS["muted"]};
    font-size: {FONTS["subtitle"]}px;
    letter-spacing: 2px;
"""

FOOTER_STYLE = f"""
    color: {COLORS["footer"]};
    font-size: {FONTS["footer"]}px;
"""
# -----------------------------QT Boxes-----------------------------
GROUP_BOX_STYLE = f"""
    QGroupBox{{
        border: 1px solid {COLORS["border"]};
        border-radius: 8px;
        margin-top: 12px;
        padding: 15px;
        font-weight: bold;
    }}
"""

COMBO_BOX_STYLE = f"""
    QComboBox {{
        background-color: {COLORS["secondary"]};
        border: 1px solid {COLORS["border"]};
        border-radius: 5px;
        padding: 8px;
        min-height: 25px;
        color: {COLORS["text"]};
    }}

    QComboBox:hover {{
        border: 1px solid {COLORS["primary"]};
    }}

    QComboBox::drop-down {{
        border: none;
    }}

    QComboBox QAbstractItemView {{
        background-color: {COLORS["secondary"]};
        color: {COLORS["text"]};
        border: none;
        outline: none;
        selection-background-color: {COLORS["primary"]};
    }}

    QComboBox QAbstractItemView::item {{
        padding: 8px;
        min-height: 25px;
        border: none;
    }}

    QComboBox QAbstractItemView::item:selected {{
        background-color: {COLORS["primary"]};
        border: none;
    }}
"""
# ----------------------------QT Buttons----------------------------
BUTTON_STYLE = f"""
    QPushButton{{
        background-color: {COLORS["primary"]};
        border: none;
        border-radius: 6px;
        padding: 12px;
        font-weight: bold;
    }}
    QPushButton:hover{{
        background-color: {COLORS["primary_hover"]};
    }}
    QPushButton:pressed{{
        background-color: {COLORS["primary_pressed"]};
    }}
"""
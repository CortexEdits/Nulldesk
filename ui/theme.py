"""Палитра Liquid Metal и общие стили виджетов."""
import customtkinter as ctk

BG = "#060608"
GLASS_FILL = "#0A0A0E"
PANEL = "#0C0C11"
PANEL_ALT = "#12121A"
PANEL_HOVER = "#191923"
NAV_ACTIVE_FILL = "#16161E"

METAL_LINE = "#4A4A55"        # тонкая 1px обводка
METAL_LINE_HI = "#8F8566"     # акцентная обводка (шампань, приглушённая)
SPECULAR = "#2A2A33"          # блик на верхней кромке стекла

GRAPHITE = "#2A2A31"
CHROME = "#C9CED6"
CHROME_DIM = "#8A8F98"
CHAMPAGNE = "#D8C79E"
CHAMPAGNE_LIGHT = "#F3E8C8"

TEXT = "#E8E4D6"
TEXT_DIM = "#8F8C84"
LABEL_DIM = "#6A6C75"

# Дашборд-акценты (дополняют шампань/хром на карточках статистики)
VIOLET = "#9C8CFF"
TEAL = "#5FE0C4"
UP = "#55D6A6"
DOWN = "#E0667A"
CARD_TOP = "#14141C"      # верх карточки-градиента
CARD_BOTTOM = "#0D0D13"   # низ карточки-градиента

RADIUS_CARD = 16
RADIUS_INNER = 12
RADIUS_SMALL = 10
FONT_FAMILY = "Segoe UI"


def font(size: int = 13, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def button_style() -> dict:
    """Единый стиль металлических кнопок: ctk.CTkButton(parent, **button_style())."""
    return dict(
        fg_color="#14141A", hover_color="#1E1E27", border_width=1,
        border_color=METAL_LINE, corner_radius=RADIUS_SMALL,
        text_color=CHAMPAGNE_LIGHT, font=font(13),
    )

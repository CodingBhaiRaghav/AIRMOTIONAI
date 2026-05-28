"""
AirMotion AI — Complete Theme Definition.

Premium dark theme with glass-morphism, gradient accents, and animations.
"""

from airmotion.constants import Colors, BORDER_RADIUS, CARD_BORDER_RADIUS


def get_stylesheet() -> str:
    """Return the complete QSS stylesheet for the application."""
    return f"""
    /* ═══════════════════════════════════════════════════════════════════
       Global Reset
       ═══════════════════════════════════════════════════════════════════ */
    QWidget {{
        color: {Colors.TEXT_PRIMARY};
        font-family: 'Segoe UI', 'Inter', 'SF Pro Display', sans-serif;
        font-size: 11px;
        selection-background-color: {Colors.ACCENT_PRIMARY};
        selection-color: #ffffff;
    }}

    QMainWindow {{
        background-color: {Colors.BG_PRIMARY};
    }}

    /* ═══════════════════════════════════════════════════════════════════
       Scrollbars
       ═══════════════════════════════════════════════════════════════════ */
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 0;
        border-radius: 4px;
    }}
    QScrollBar::handle:vertical {{
        background: {Colors.BG_HOVER};
        border-radius: 4px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {Colors.ACCENT_PRIMARY};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
    }}
    QScrollBar:horizontal {{
        background: transparent;
        height: 8px;
        border-radius: 4px;
    }}
    QScrollBar::handle:horizontal {{
        background: {Colors.BG_HOVER};
        border-radius: 4px;
        min-width: 30px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background: {Colors.ACCENT_PRIMARY};
    }}

    /* ═══════════════════════════════════════════════════════════════════
       Buttons — Global
       ═══════════════════════════════════════════════════════════════════ */
    QPushButton {{
        background-color: {Colors.BG_CARD};
        border: 1px solid {Colors.BORDER};
        border-radius: 8px;
        padding: 8px 16px;
        color: {Colors.TEXT_PRIMARY};
        font-weight: 500;
        font-size: 12px;
    }}
    QPushButton:hover {{
        background-color: {Colors.BG_HOVER};
        border: 1px solid {Colors.BORDER_HOVER};
    }}
    QPushButton:pressed {{
        background-color: {Colors.BG_TERTIARY};
    }}
    QPushButton:disabled {{
        color: {Colors.TEXT_MUTED};
        background-color: {Colors.BG_INPUT};
        border-color: {Colors.BORDER};
    }}

    /* Primary accent button */
    QPushButton#primaryButton {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {Colors.ACCENT_GRADIENT_START}, stop:1 {Colors.ACCENT_GRADIENT_END});
        border: none;
        color: #ffffff;
        font-weight: bold;
        padding: 10px 20px;
        border-radius: 8px;
    }}
    QPushButton#primaryButton:hover {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {Colors.ACCENT_PRIMARY_LIGHT}, stop:1 {Colors.ACCENT_SECONDARY_LIGHT});
    }}

    /* Danger button */
    QPushButton#dangerButton {{
        background-color: {Colors.ERROR};
        border: none;
        color: #ffffff;
        font-weight: bold;
    }}
    QPushButton#dangerButton:hover {{
        background-color: #ff7675;
    }}

    /* ═══════════════════════════════════════════════════════════════════
       Sidebar
       ═══════════════════════════════════════════════════════════════════ */
    QWidget#sidebar {{
        background-color: {Colors.BG_SECONDARY};
        border-right: 1px solid {Colors.BORDER};
    }}

    QPushButton.SidebarButton {{
        background-color: transparent;
        border: none;
        border-radius: 8px;
        text-align: left;
        padding: 10px 16px;
        margin: 3px 10px;
        color: {Colors.TEXT_SECONDARY};
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton.SidebarButton:hover {{
        background-color: {Colors.BG_HOVER};
        color: {Colors.TEXT_PRIMARY};
    }}
    QPushButton.SidebarButton:checked {{
        background-color: rgba(108, 92, 231, 0.15);
        color: {Colors.ACCENT_PRIMARY_LIGHT};
        border-left: 3px solid {Colors.ACCENT_PRIMARY};
        border-radius: 0px;
        border-top-right-radius: 8px;
        border-bottom-right-radius: 8px;
    }}

    /* ═══════════════════════════════════════════════════════════════════
       Title Bar
       ═══════════════════════════════════════════════════════════════════ */
    QWidget#titleBar {{
        background-color: {Colors.BG_PRIMARY};
        border-bottom: 1px solid {Colors.BORDER};
    }}
    QLabel#windowTitle {{
        font-weight: bold;
        font-size: 13px;
        color: {Colors.TEXT_PRIMARY};
        letter-spacing: 0.5px;
    }}
    QLabel#appSubtitle {{
        font-size: 10px;
        color: {Colors.TEXT_MUTED};
        letter-spacing: 1px;
    }}

    /* ═══════════════════════════════════════════════════════════════════
       Cards
       ═══════════════════════════════════════════════════════════════════ */
    QFrame.Card {{
        background-color: {Colors.BG_CARD};
        border: 1px solid {Colors.BORDER};
        border-radius: {CARD_BORDER_RADIUS}px;
    }}
    QFrame.Card:hover {{
        border: 1px solid {Colors.BORDER_HOVER};
    }}
    QLabel.CardTitle {{
        font-weight: bold;
        font-size: 14px;
        color: {Colors.TEXT_PRIMARY};
    }}
    QLabel.CardSubtitle {{
        font-size: 11px;
        color: {Colors.TEXT_SECONDARY};
    }}

    /* ═══════════════════════════════════════════════════════════════════
       Gesture Reference Cards
       ═══════════════════════════════════════════════════════════════════ */
    QFrame#gestureCard {{
        background-color: {Colors.BG_CARD};
        border: 1px solid {Colors.BORDER};
        border-radius: 12px;
        padding: 8px;
    }}
    QFrame#gestureCard:hover {{
        border: 1px solid {Colors.BORDER_ACCENT};
        background-color: {Colors.BG_HOVER};
    }}
    QLabel#gestureName {{
        font-weight: bold;
        font-size: 12px;
        color: {Colors.ACCENT_PRIMARY_LIGHT};
    }}
    QLabel#gestureAction {{
        font-size: 10px;
        color: {Colors.TEXT_SECONDARY};
    }}
    QLabel#gestureShortcut {{
        font-size: 9px;
        color: {Colors.TEXT_MUTED};
        background-color: {Colors.BG_INPUT};
        border-radius: 4px;
        padding: 2px 6px;
    }}

    /* ═══════════════════════════════════════════════════════════════════
       Sliders
       ═══════════════════════════════════════════════════════════════════ */
    QSlider::groove:horizontal {{
        border-radius: 3px;
        height: 6px;
        background: {Colors.BG_INPUT};
    }}
    QSlider::handle:horizontal {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 {Colors.ACCENT_PRIMARY}, stop:1 {Colors.ACCENT_PRIMARY_LIGHT});
        width: 16px;
        height: 16px;
        margin: -5px 0;
        border-radius: 8px;
    }}
    QSlider::handle:horizontal:hover {{
        background: {Colors.ACCENT_PRIMARY_LIGHT};
    }}
    QSlider::sub-page:horizontal {{
        background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {Colors.ACCENT_PRIMARY}, stop:1 {Colors.ACCENT_SECONDARY});
        border-radius: 3px;
    }}

    /* ═══════════════════════════════════════════════════════════════════
       Combo Boxes
       ═══════════════════════════════════════════════════════════════════ */
    QComboBox {{
        background-color: {Colors.BG_INPUT};
        border: 1px solid {Colors.BORDER};
        border-radius: 6px;
        padding: 6px 12px;
        color: {Colors.TEXT_PRIMARY};
        min-width: 120px;
    }}
    QComboBox:hover {{
        border: 1px solid {Colors.BORDER_HOVER};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {Colors.BG_CARD};
        border: 1px solid {Colors.BORDER};
        border-radius: 8px;
        selection-background-color: {Colors.ACCENT_PRIMARY};
        selection-color: #ffffff;
        outline: none;
        padding: 4px;
    }}

    /* ═══════════════════════════════════════════════════════════════════
       Labels — general styling
       ═══════════════════════════════════════════════════════════════════ */
    QLabel#sectionTitle {{
        font-weight: bold;
        font-size: 18px;
        color: {Colors.TEXT_PRIMARY};
    }}
    QLabel#sectionSubtitle {{
        font-size: 12px;
        color: {Colors.TEXT_SECONDARY};
    }}
    QLabel#statusActive {{
        color: {Colors.SUCCESS};
        font-weight: bold;
    }}
    QLabel#statusPaused {{
        color: {Colors.WARNING};
        font-weight: bold;
    }}
    QLabel#statusError {{
        color: {Colors.ERROR};
        font-weight: bold;
    }}

    /* ═══════════════════════════════════════════════════════════════════
       Tooltips
       ═══════════════════════════════════════════════════════════════════ */
    QToolTip {{
        background-color: {Colors.BG_CARD};
        color: {Colors.TEXT_PRIMARY};
        border: 1px solid {Colors.BORDER_ACCENT};
        border-radius: 6px;
        padding: 6px 10px;
        font-size: 11px;
    }}
    """

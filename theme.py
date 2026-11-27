"""Bright theme for FAT32 Formatter (Qt style sheet). Colors are in one place so they're easy to change."""

ACCENT = "#5B6CFF"
ACCENT_2 = "#9B5CF6"
TEXT = "#1E2433"
MUTED = "#7A8499"
BG = "#F4F6FB"
CARD = "#FFFFFF"
BORDER = "#E3E8F2"
SUCCESS = "#0F9D6B"
ERROR = "#D93654"

STYLE = f"""
QMainWindow, QWidget#centralwidget {{ background: {BG}; }}
QWidget {{ color: {TEXT}; font-size: 10pt; }}

QLabel#lblHeader {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {ACCENT}, stop:1 {ACCENT_2});
    border: none;
}}
QLabel#lblTitle {{ color: white; font-size: 20pt; font-weight: 700; background: transparent; }}
QLabel#lblSubtitle {{ color: rgba(255,255,255,0.88); font-size: 10pt; background: transparent; }}
QLabel#lblIcon {{ background: transparent; }}

QLabel#lblCardDrive, QLabel#lblCardOptions {{
    background: {CARD}; border: 1px solid {BORDER}; border-radius: 16px;
}}
QLabel#lblDriveCaption, QLabel#lblLabelCaption, QLabel#lblClusterCaption {{
    color: {MUTED}; font-size: 8pt; font-weight: 700; letter-spacing: 1px; background: transparent;
}}
QLabel#lblDetails {{ color: {MUTED}; background: transparent; }}

QComboBox, QLineEdit {{
    background: #F8FAFE; border: 1px solid {BORDER}; border-radius: 10px;
    padding: 0 12px; min-height: 38px; selection-background-color: {ACCENT};
}}
QComboBox:hover, QLineEdit:hover {{ border-color: #C9D2E6; }}
QComboBox:focus, QLineEdit:focus {{ border: 2px solid {ACCENT}; background: white; }}
QComboBox:disabled, QLineEdit:disabled {{ color: #A9B1C2; background: #F1F3F8; }}
QComboBox::drop-down {{ border: none; width: 34px; }}
QComboBox::down-arrow {{ image: url(%CHEVRON%); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{
    background: white; border: 1px solid {BORDER}; border-radius: 8px; padding: 4px;
    selection-background-color: #EEF0FF; selection-color: {TEXT}; outline: 0;
}}
QComboBox QAbstractItemView::item {{ min-height: 30px; padding: 0 8px; }}

QCheckBox {{ background: transparent; spacing: 8px; color: {TEXT}; }}
QCheckBox::indicator {{
    width: 18px; height: 18px; border-radius: 5px; border: 1.5px solid #C3CBDD; background: white;
}}
QCheckBox::indicator:hover {{ border-color: {ACCENT}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; image: url(%CHECK%); }}

QPushButton#btnRefresh {{
    background: #F8FAFE; border: 1px solid {BORDER}; border-radius: 10px;
    font-size: 16pt; color: {ACCENT}; padding-bottom: 3px;
}}
QPushButton#btnRefresh:hover {{ background: #EEF0FF; border-color: #C9D2E6; }}
QPushButton#btnRefresh:pressed {{ background: #E2E6FF; }}

QPushButton#btnFormat {{
    color: white; font-size: 12pt; font-weight: 700; border: none; border-radius: 14px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT}, stop:1 {ACCENT_2});
}}
QPushButton#btnFormat:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6E7DFF, stop:1 #AA70F8);
}}
QPushButton#btnFormat:pressed {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4B5BEE, stop:1 #8A4BE6);
}}
QPushButton#btnFormat:disabled {{ background: #D5DAE6; color: #F4F6FB; }}

QLabel#lblWarning {{
    background: #FFF5E6; color: #A35A00; border: 1px solid #FFE1B3; border-radius: 10px;
    padding: 0 14px;
}}
QProgressBar {{ background: #E6EAF3; border: none; border-radius: 4px; }}
QProgressBar::chunk {{
    border-radius: 4px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT}, stop:1 {ACCENT_2});
}}
QLabel#lblStatus {{ color: {MUTED}; background: transparent; }}
QToolTip {{ background: {TEXT}; color: white; border: none; padding: 6px; border-radius: 6px; }}
"""

CHECK_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 18 18"><path d="M4 9.5l3.2 3L14 5.5" '
             'fill="none" stroke="white" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>')


CHEVRON_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 12"><path d="M2.5 4.5L6 8l3.5-3.5" '
               'fill="none" stroke="#7A8499" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def stylesheet(check_icon_path, chevron_path):
    return (STYLE.replace("%CHECK%", check_icon_path.replace("\\", "/"))
                 .replace("%CHEVRON%", chevron_path.replace("\\", "/")))

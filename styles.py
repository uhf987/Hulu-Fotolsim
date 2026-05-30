# styles.py
# Premium Dark Style Sheet (QSS) for FotoIsim Application

QSS_STYLE = """
/* Global Window Styles */
QMainWindow {
    background-color: #121214;
    color: #ffffff;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
}

/* Sidebar and Panel Container Cards */
QFrame#sidebar_left, QFrame#sidebar_right, QFrame#center_panel {
    background-color: #1a1a1e;
    border: 1px solid #2d2d34;
    border-radius: 12px;
}

/* Labels and Typography */
QLabel {
    color: #ffffff;
}

QLabel#title_label {
    font-size: 18px;
    font-weight: bold;
    color: #ffffff;
    margin-bottom: 5px;
}

QLabel#subtitle_label {
    font-size: 11px;
    color: #8b8b98;
}

QLabel#section_header {
    font-size: 14px;
    font-weight: bold;
    color: #3a86f0;
    padding-bottom: 4px;
    border-bottom: 2px solid #2d2d34;
}

QLabel#preview_label {
    font-size: 13px;
    font-weight: bold;
    color: #2ec4b6;
    padding: 8px;
    background-color: #142825;
    border: 1px dashed #2ec4b6;
    border-radius: 6px;
}

QLabel#image_counter {
    font-size: 12px;
    color: #a0a0ab;
    font-weight: bold;
}

/* Text Inputs and Search Bars */
QLineEdit {
    background-color: #25252b;
    color: #ffffff;
    border: 1px solid #33333d;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
    selection-background-color: #3a86f0;
}

QLineEdit:focus {
    border: 1px solid #3a86f0;
    background-color: #2a2a32;
}

QLineEdit#search_input {
    padding: 6px 10px;
    font-size: 12px;
    border-radius: 15px;
}

/* Buttons Styling */
QPushButton {
    background-color: #2d2d34;
    color: #ffffff;
    border: 1px solid #3d3d47;
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #3d3d47;
    border-color: #4d4d57;
}

QPushButton:pressed {
    background-color: #1e1e24;
}

QPushButton#btn_primary {
    background-color: #3a86f0;
    color: #ffffff;
    border: none;
}

QPushButton#btn_primary:hover {
    background-color: #4f96f2;
}

QPushButton#btn_primary:pressed {
    background-color: #2c6ec7;
}

QPushButton#btn_success {
    background-color: #2ec4b6;
    color: #0b2623;
    border: none;
}

QPushButton#btn_success:hover {
    background-color: #42d1c4;
}

QPushButton#btn_success:pressed {
    background-color: #24a195;
}

QPushButton#btn_accent {
    background-color: #1e293b;
    color: #3a86f0;
    border: 1px solid #2d3d5a;
}

QPushButton#btn_accent:hover {
    background-color: #2d3d5a;
}

QPushButton#btn_danger {
    background-color: #441728;
    color: #ff006e;
    border: 1px solid #661e38;
}

QPushButton#btn_danger:hover {
    background-color: #551e33;
    color: #ff338f;
}

/* Small Tag/Chip Buttons */
QPushButton#btn_tag_item {
    background-color: #222227;
    color: #e2e2e9;
    border: 1px solid #2d2d34;
    border-radius: 12px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: normal;
    text-align: left;
}

QPushButton#btn_tag_item:hover {
    background-color: #2d2d34;
    border-color: #3a86f0;
    color: #ffffff;
}

/* List Widgets and ScrollAreas */
QListWidget {
    background-color: #1d1d22;
    border: 1px solid #2d2d34;
    border-radius: 8px;
    color: #ffffff;
    padding: 5px;
    outline: 0;
}

QListWidget::item {
    background-color: #222227;
    border-radius: 6px;
    padding: 8px;
    margin-bottom: 4px;
    color: #e2e2e9;
    border: 1px solid transparent;
}

QListWidget::item:hover {
    background-color: #2d2d34;
    color: #ffffff;
    border: 1px solid #33333d;
}

QListWidget::item:selected {
    background-color: #273b5c;
    color: #ffffff;
    border: 1px solid #3a86f0;
}

QScrollArea {
    border: none;
    background-color: transparent;
}

/* ScrollBar Customization */
QScrollBar:vertical {
    border: none;
    background-color: #121214;
    width: 8px;
    margin: 0px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background-color: #2d2d34;
    min-height: 20px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background-color: #3a86f0;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: none;
}

QScrollBar:horizontal {
    border: none;
    background-color: #121214;
    height: 8px;
    margin: 0px;
    border-radius: 4px;
}

QScrollBar::handle:horizontal {
    background-color: #2d2d34;
    min-width: 20px;
    border-radius: 4px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #3a86f0;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* Progress Bar */
QProgressBar {
    border: 1px solid #2d2d34;
    background-color: #1d1d22;
    height: 12px;
    text-align: center;
    border-radius: 6px;
    color: transparent;
}

QProgressBar::chunk {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3a86f0, stop:1 #2ec4b6);
    border-radius: 5px;
}

/* Tooltips */
QToolTip {
    background-color: #222227;
    color: #ffffff;
    border: 1px solid #3a86f0;
    padding: 6px;
    border-radius: 4px;
    font-size: 11px;
}

/* Menu Bar and Dialogs */
QMenuBar {
    background-color: #121214;
    color: #ffffff;
    border-bottom: 1px solid #2d2d34;
}

QMenuBar::item:selected {
    background-color: #222227;
}

QDialog {
    background-color: #121214;
    border: 1px solid #2d2d34;
}
"""

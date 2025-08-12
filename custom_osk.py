from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QHBoxLayout, QVBoxLayout, QGraphicsDropShadowEffect
)

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QKeyEvent, QColor, QFont

class OnScreenKeyboard(QWidget):
    hideRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.shift = False
        self.target_widget = None

        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setFixedSize(320, 124)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self.setStyleSheet("""
            QWidget {
               background-color: rgba(0, 0, 0, 80);
            }
            QPushButton {
                font-size: 8pt;
                color: #F29D1C;
                background-color: #062D70;
                border-radius: 6px;
                min-width: 30px;
                min-height: 16px;
                padding: 2px;
            }
            QPushButton:hover {
                background-color: #0A4D9C;
            }
        """)

        main_layout = QVBoxLayout()
        main_layout.setSpacing(2)
        main_layout.setContentsMargins(4, 4, 4, 4)
        self.setLayout(main_layout)

        rows = [
            (0, 0, ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0']),
            (15, 15, list("QWERTYUIOP")),
            (30, 30, list("ASDFGHJKL")),
            (45, 45, ['⇧ Shift'] + list("ZXCVBNM") + ['⌫']),
            (60, 60, ['Space', 'Hide'])
        ]

        for left_indent, right_indent, row_keys in rows:
            row_layout = QHBoxLayout()
            row_layout.setContentsMargins(left_indent, 0, right_indent, 0)
            row_layout.setSpacing(2)

            for key in row_keys:
                button = QPushButton(str(key))
                shadow = QGraphicsDropShadowEffect()
                shadow.setBlurRadius(20)
                shadow.setOffset(2, 2)
                shadow.setColor(QColor(0, 0, 0, 180))
                button.setGraphicsEffect(shadow)
                button.clicked.connect(self.handle_key_press)
                row_layout.addWidget(button)

            main_layout.addLayout(row_layout)

    def set_target_widget(self, widget):
        self.target_widget = widget

    def handle_key_press(self):
        sender = self.sender()
        key_text = sender.text()

        focus_widget = self.target_widget
        if not focus_widget:
            return

        focus_widget.setFocus()

        if key_text in ['⇧ Shift', 'Shift']:
            self.shift = not self.shift
            self.update_keys()
        elif key_text in ['⌫', 'Backspace']:
            event = QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Backspace, Qt.NoModifier)
            QApplication.postEvent(focus_widget, event)
        elif key_text == 'Space':
            event = QKeyEvent(QKeyEvent.KeyPress, 0, Qt.NoModifier, " ")
            QApplication.postEvent(focus_widget, event)
        elif key_text == 'Hide':
            self.hideRequested.emit()
        else:
            char = key_text.upper() if self.shift else key_text.lower()
            event = QKeyEvent(QKeyEvent.KeyPress, 0, Qt.NoModifier, char)
            QApplication.postEvent(focus_widget, event)
            if self.shift:
                self.shift = False
                self.update_keys()

    def update_keys(self):
        for button in self.findChildren(QPushButton):
            txt = button.text()
            if len(txt) == 1 and txt.isalpha():
                if self.shift:
                    button.setText(txt.upper())
                else:
                    button.setText(txt.lower())

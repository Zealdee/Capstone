# login.py
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import sys
from adminpanel import AdminPanel
import sqlite3
from custom_osk import OnScreenKeyboard
import os

import os
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))


class CustomLineEdit(QLineEdit):
    def __init__(self, parent=None, icon_path=None):
        super().__init__(parent)
        self.icon_path = icon_path

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.icon_path:
            painter = QPainter(self)
            pixmap = QPixmap(self.icon_path)
            scaled_pixmap = pixmap.scaled(20, 20, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            painter.drawPixmap(15, (self.height() - 20) // 2, scaled_pixmap)

class LoginApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Login Page")
        self.setGeometry(0, 0, 720, 400)
        

        self.keyboard = OnScreenKeyboard()
        self.keyboard.hide()
        self.keyboard.hideRequested.connect(self.hide_keyboard)
        self.current_input = None
        self.ignore_focus = False

        self.initUI()
        self.username_input.installEventFilter(self)
        self.password_input.installEventFilter(self)
        self.center()

        QTimer.singleShot(100, self.clear_initial_focus)

    def clear_initial_focus(self):
        self.setFocus()

    def initUI(self):
        self.mainback = QFrame(self)
        self.mainback.setGeometry(0, 0, 720, 400)
        self.mainback.setObjectName("MBG")

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setOffset(0, 0)
        shadow.setColor(QColor(0, 0, 0, 100))

        self.login_box = QFrame(self)
        self.login_box.setGeometry(390, 10, 320, 380)
        self.login_box.setObjectName("login_box")
        self.login_box.setGraphicsEffect(shadow)

        self.title_label = QLabel("ROSSES", self.login_box)
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setObjectName("title_label")
        self.title_label.setGeometry(-115, 16, 560, 30)

        self.subtitle_label = QLabel("Road Surface Severity Scanner", self.login_box)
        self.subtitle_label.setAlignment(Qt.AlignCenter)
        self.subtitle_label.setObjectName("subtitle_label")
        self.subtitle_label.setGeometry(-110, 48, 560, 25)

        self.login_label = QLabel("LOGIN", self.login_box)
        self.login_label.setAlignment(Qt.AlignCenter)
        self.login_label.setObjectName("login_label")
        self.login_label.setGeometry(-115, 100, 560, 25)

        self.instruction_label = QLabel("*Please Login using Provided Account*", self.login_box)
        self.instruction_label.setAlignment(Qt.AlignCenter)
        self.instruction_label.setObjectName("sub_text")
        self.instruction_label.setGeometry(-115, 124, 560, 20)

        self.user_label = QLabel("Username*", self.login_box)
        self.user_label.setObjectName("sub_text")
        self.user_label.setGeometry(23, 148, 200, 20)

        self.username_input = CustomLineEdit(self.login_box, "user.png")
        self.username_input.setGeometry(23, 166, 280, 30)
        self.username_input.setObjectName("input_field")
        self.username_input.setTextMargins(40, 0, 10, 0)

        self.pass_label = QLabel("Password*", self.login_box)
        self.pass_label.setObjectName("sub_text")
        self.pass_label.setGeometry(23, 202, 200, 20)

        self.password_input = CustomLineEdit(self.login_box, "pass.png")
        self.password_input.setGeometry(23, 220, 280, 30)
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setObjectName("input_field")
        self.password_input.setTextMargins(40, 0, 10, 0)

        self.message_label = QLabel("", self.login_box)
        self.message_label.setAlignment(Qt.AlignCenter)
        self.message_label.setObjectName("message_label")
        self.message_label.setGeometry(-30, 248, 280, 30)

        self.login_button = QPushButton("LOGIN", self.login_box)
        self.login_button.setGeometry(23, 288, 280, 40)
        self.login_button.setObjectName("LoginbtnBR")
        self.login_button.clicked.connect(self.validate_login)

        self.load_styles()

    def center(self):
        qr = self.frameGeometry()
        cp = QDesktopWidget().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def load_styles(self):
  
        script_dir = os.path.dirname(os.path.realpath(__file__))
        css_path = os.path.join(script_dir, "design.css")

        with open(css_path, "r") as file:
            self.setStyleSheet(file.read())

    def validate_login(self):
        username = self.username_input.text()
        password = self.password_input.text()
        try:
            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            cursor.execute("SELECT role FROM users WHERE username=? AND password=?", (username, password))
            result = cursor.fetchone()
            conn.close()
            if result:
                self.close()
                if result[0] == "admin":
                    self.open_admin_panel()
                else:
                    self.open_dashboard()
            else:
                self.message_label.setText("Invalid username or password.")
                self.message_label.setStyleSheet("color: red;")
        except Exception as e:
            self.message_label.setText(f"Login Error: {str(e)}")
            self.message_label.setStyleSheet("color: red;")

    def open_admin_panel(self):
        self.admin_window = AdminPanel()
        self.admin_window.show()

    def open_dashboard(self):
        from update_dashboard import dashboard_OUT
        self.main_frame = dashboard_OUT()
        self.main_frame.show()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.FocusIn and isinstance(obj, QLineEdit):
            if self.ignore_focus:
                self.ignore_focus = False
                return False
            self.current_input = obj
            self.show_keyboard_on_login_box()
        return super().eventFilter(obj, event)

    def show_keyboard_on_login_box(self):
        if not self.current_input:
            return
        pos = self.current_input.mapToGlobal(QPoint(0, self.current_input.height() + 5))
        self.keyboard.move(pos)
        if not self.keyboard.isVisible():
            self.keyboard.show()
        self.keyboard.raise_()
        self.keyboard.activateWindow()
        self.keyboard.set_target_widget(self.current_input)
        self.current_input.setFocus()

    def hide_keyboard(self):
        self.keyboard.hide()
        if self.current_input:
            self.ignore_focus = True
            self.current_input.clearFocus()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = LoginApp()
    window.show()
    window.showMaximized()
    sys.exit(app.exec_())

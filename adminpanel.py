from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import sqlite3
import sys
import os
from custom_osk import OnScreenKeyboard  


class AdminPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Admin Panel - Manage Users")
        self.resize(700, 420)
        self.initUI()
        self.load_styles()

        self.keyboard = OnScreenKeyboard()
        self.keyboard.hideRequested.connect(self.handle_keyboard_hide)
        self.keyboard.set_target_widget(None)

        self.ignore_focus = False  

        app = QApplication.instance()
        app.focusChanged.connect(self.on_focus_change)

    def initUI(self):
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Blue background frame
        self.main_panel = QFrame(self)
        self.main_panel.setObjectName("admin_panel")
        panel_layout = QVBoxLayout(self.main_panel)
        panel_layout.setContentsMargins(40, 40, 40, 40)
        panel_layout.setSpacing(20)

        # Top bar with back button
        top_bar = QHBoxLayout()
        self.back_button = QPushButton("", self.main_panel)
        self.back_button.setFixedSize(40, 40)
        self.back_button.setObjectName("backbutton")
        self.back_button.setCursor(Qt.PointingHandCursor)
        self.back_button.clicked.connect(self.go_back_to_login)
        top_bar.addWidget(self.back_button)
        top_bar.addStretch()
        panel_layout.addLayout(top_bar)

        # User list area
        self.list_area = QFrame(self.main_panel)
        self.list_area.setObjectName("list_container")
        list_layout = QVBoxLayout(self.list_area)
        self.user_list = QListWidget(self.list_area)
        self.user_list.setObjectName("user_list")
        list_layout.addWidget(self.user_list)
        panel_layout.addWidget(self.list_area)

        # Input fields
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username...")
        self.username_input.setObjectName("input_field")

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password...")
        self.password_input.setObjectName("input_field")

        self.role_input = QComboBox()
        self.role_input.addItems(["USER", "ADMIN"])
        self.role_input.setObjectName("role_dropdown")

        panel_layout.addWidget(self.username_input)
        panel_layout.addWidget(self.password_input)
        panel_layout.addWidget(self.role_input)

        # Action buttons
        btn_layout = QHBoxLayout()
        self.delete_button = QPushButton("DELETE USER")
        self.delete_button.setObjectName("delete_btn")
        self.delete_button.clicked.connect(self.delete_user)

        self.add_button = QPushButton("ADD USER")
        self.add_button.setObjectName("add_btn")
        self.add_button.clicked.connect(self.add_user)

        btn_layout.addWidget(self.delete_button)
        btn_layout.addWidget(self.add_button)
        panel_layout.addLayout(btn_layout)

        # Message label
        self.message_label = QLabel("")
        self.message_label.setAlignment(Qt.AlignCenter)
        self.message_label.setObjectName("admin_message")
        panel_layout.addWidget(self.message_label)

        main_layout.addWidget(self.main_panel)
        self.refresh_users()

    def load_styles(self):
        try:
            with open("design.css", "r") as file:
                self.setStyleSheet(file.read())
        except Exception as e:
            print(f"Error loading CSS: {str(e)}")

    def refresh_users(self):
        self.user_list.clear()
        try:
            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            cursor.execute("SELECT username, role FROM users")
            for username, role in cursor.fetchall():
                self.user_list.addItem(f"{username} ({role})")
            conn.close()
        except Exception as e:
            self.message_label.setText(f"Error loading users: {str(e)}")
            self.message_label.setStyleSheet("color: #FF6B6B;")

    def add_user(self):
        uname = self.username_input.text()
        pwd = self.password_input.text()
        role = self.role_input.currentText().lower()

        if not uname or not pwd:
            self.message_label.setText("Please enter username and password")
            self.message_label.setStyleSheet("color: #FF6B6B;")
            return

        try:
            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users VALUES (?, ?, ?)", (uname, pwd, role))
            conn.commit()
            conn.close()
            self.message_label.setText(f"User '{uname}' added successfully")
            self.message_label.setStyleSheet("color: #00CC66;")
            self.username_input.clear()
            self.password_input.clear()
            self.refresh_users()
        except sqlite3.IntegrityError:
            self.message_label.setText(f"User '{uname}' already exists")
            self.message_label.setStyleSheet("color: #FF6B6B;")
        except Exception as e:
            self.message_label.setText(f"Error: {str(e)}")
            self.message_label.setStyleSheet("color: #FF6B6B;")

    def delete_user(self):
        selected = self.user_list.currentItem()
        if not selected:
            self.message_label.setText("Please select a user to delete")
            self.message_label.setStyleSheet("color: #FF6B6B;")  
            return

        try:
            uname = selected.text().split(" (")[0]  
            conn = sqlite3.connect("users.db")
            cursor = conn.cursor()
            cursor.execute("DELETE FROM users WHERE username=?", (uname,))
            conn.commit()
            conn.close()

            self.message_label.setText(f"User '{uname}' deleted successfully")
            self.message_label.setStyleSheet("color: #00CC66;") 
            self.refresh_users()
        except Exception as e:
            self.message_label.setText(f"Error: {str(e)}")
            self.message_label.setStyleSheet("color: #FF6B6B;")

    def go_back_to_login(self):
        try:
            from login import LoginApp  
            self.login_window = LoginApp()
            self.login_window.show()
            self.close()
        except Exception as e:
            print(f"Failed to return to login: {e}")

    def handle_keyboard_hide(self):
        self.ignore_focus = True  
        self.keyboard.hide()
        QTimer.singleShot(100, self.reset_ignore_focus)

    def reset_ignore_focus(self):
        self.ignore_focus = False

    def on_focus_change(self, old, now):
        if self.ignore_focus:
            return

        if now in (self.username_input, self.password_input):
            self.show_keyboard(now)
        elif now is None or (now != self.username_input and now != self.password_input and not self.keyboard.isAncestorOf(now)):
            self.keyboard.hide()

    def show_keyboard(self, widget):
        self.keyboard.set_target_widget(widget)
        if not self.keyboard.isVisible():

            pos = widget.mapToGlobal(QPoint(0, widget.height()))
            
            pos.setY(pos.y() + 5)
            
            self.keyboard.move(pos)
            self.keyboard.show()
            self.keyboard.raise_()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = AdminPanel()
    window.show()
    window.showMaximized()
    sys.exit(app.exec_())

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import sqlite3
import sys
import os
from custom_osk import OnScreenKeyboard


class ConfirmBox(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Street Confirmation Box")
        self.resize(720, 400)
        self.parent_dashboard = parent

        self.ignore_focus = False

        
        self.initUI()
        self.load_styles()

        
        self.keyboard = OnScreenKeyboard()
        self.keyboard.hideRequested.connect(self.handle_keyboard_hide)
        self.keyboard.set_target_widget(None)
        self.keyboard.hide()

      
        app = QApplication.instance()
        app.focusChanged.connect(self.on_focus_change)

        
        if self.parent_dashboard:
            self.parent_dashboard.hide()

        
        if parent:
            self.center_on_parent(parent)
            self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)
        else:
            self.center()

    def center_on_parent(self, parent):
        try:
            parent_rect = parent.geometry()
            parent_center = parent_rect.center()
            this_rect = self.frameGeometry()
            self.move(parent_center.x() - this_rect.width() // 2,
                      parent_center.y() - this_rect.height() // 2)
        except Exception:
            self.center()

    def center(self):
        qr = self.frameGeometry()
        cp = QDesktopWidget().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def initUI(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.main_panel = QFrame(self)
        self.main_panel.setObjectName("admin_panel")
        panel_layout = QVBoxLayout(self.main_panel)
        panel_layout.setContentsMargins(40, 40, 40, 40)
        panel_layout.setSpacing(20)

        title_label = QLabel("Street Management System")
        title_label.setObjectName("title_label")
        title_label.setAlignment(Qt.AlignCenter)
        panel_layout.addWidget(title_label)

        self.list_area = QFrame(self.main_panel)
        self.list_area.setObjectName("list_container")
        list_layout = QVBoxLayout(self.list_area)
        self.street_list = QListWidget(self.list_area)
        self.street_list.setObjectName("street_list")
        self.street_list.itemSelectionChanged.connect(self.update_camera_button_state)
        list_layout.addWidget(self.street_list)
        panel_layout.addWidget(self.list_area)

        self.street_input = QLineEdit()
        self.street_input.setPlaceholderText("Street name...")
        self.street_input.setObjectName("input_field")
        panel_layout.addWidget(self.street_input)

        btn_layout = QHBoxLayout()
        self.delete_button = QPushButton("DELETE STREET")
        self.delete_button.setObjectName("delete_btn")
        self.delete_button.clicked.connect(self.delete_street)
        btn_layout.addWidget(self.delete_button)

        self.add_button = QPushButton("ADD STREET")
        self.add_button.setObjectName("add_btn")
        self.add_button.clicked.connect(self.add_street)
        btn_layout.addWidget(self.add_button)

        panel_layout.addLayout(btn_layout)

        self.camera_button = QPushButton("OPEN CAMERA")
        self.camera_button.setObjectName("camera_btn")
        self.camera_button.clicked.connect(self.open_camera)
        self.camera_button.setEnabled(False)
        panel_layout.addWidget(self.camera_button)

        self.back_button = QPushButton("BACK TO DASHBOARD")
        self.back_button.setObjectName("back_btn")
        self.back_button.clicked.connect(self.back_to_dashboard)
        panel_layout.addWidget(self.back_button)

        self.message_label = QLabel("")
        self.message_label.setAlignment(Qt.AlignCenter)
        self.message_label.setObjectName("admin_message")
        panel_layout.addWidget(self.message_label)

        main_layout.addWidget(self.main_panel)

        self.refresh_streets()
        
    def load_styles(self):
        try:
            with open("design.css", "r") as file:
                style = file.read()
                self.setStyleSheet(style)
        except Exception as e:
            print(f"Error loading CSS: {e}")

    def update_camera_button_state(self):
        self.camera_button.setEnabled(self.street_list.currentItem() is not None)

    def open_camera(self):
        selected = self.street_list.currentItem()
        if selected:
            street_name = selected.text()
            self.message_label.setText(f"Opening camera for street: {street_name}")
            self.message_label.setStyleSheet("color: #00CC66;")
            try:
                with open("selected_street.txt", "w") as f:
                    f.write(street_name)
                with open("confirmbox_ref.txt", "w") as f:
                    f.write("from_confirmbox")

                self.hide()
                from integrated_cam_out import cam_box1
                self.cam_instance = cam_box1()
                self.cam_instance.show()
            except Exception as e:
                self.message_label.setText(f"Error opening camera: {e}")
                self.message_label.setStyleSheet("color: #FF6B6B;")
                import traceback
                print(traceback.format_exc())
        else:
            self.message_label.setText("Please select a street first")
            self.message_label.setStyleSheet("color: #FF6B6B;")

    def back_to_dashboard(self):
        if self.parent_dashboard:
            self.parent_dashboard.show()
        self.close()

    def closeEvent(self, event):
        for f in ["selected_street.txt", "confirmbox_ref.txt", "parent_dashboard_ref.txt"]:
            if os.path.exists(f):
                try:
                    os.remove(f)
                except Exception:
                    pass

        if self.parent_dashboard:
            self.parent_dashboard.show()

        if self.keyboard.isVisible():
            self.keyboard.hide()

        event.accept()

    def refresh_streets(self):
        self.street_list.clear()
        try:
            conn = sqlite3.connect("streets.db")
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='streets'")
            if not cursor.fetchone():
                cursor.execute("CREATE TABLE streets (name TEXT PRIMARY KEY)")
                conn.commit()

            cursor.execute("SELECT name FROM streets ORDER BY name")
            rows = cursor.fetchall()
            for row in rows:
                self.street_list.addItem(row[0])
            conn.close()

            if self.street_list.count() == 0:
                self.message_label.setText("No streets found. Add a street to begin.")
                self.message_label.setStyleSheet("color: #FFA500;")

        except Exception as e:
            self.message_label.setText(f"Error loading streets: {e}")
            self.message_label.setStyleSheet("color: #FF6B6B;")

    def add_street(self):
        street_name = self.street_input.text().strip()
        if not street_name:
            self.message_label.setText("Please enter a street name")
            self.message_label.setStyleSheet("color: #FF6B6B;")
            return
        try:
            conn = sqlite3.connect("streets.db")
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='streets'")
            if not cursor.fetchone():
                cursor.execute("CREATE TABLE streets (name TEXT PRIMARY KEY)")
                conn.commit()

            cursor.execute("INSERT INTO streets VALUES (?)", (street_name,))
            conn.commit()
            conn.close()
            self.message_label.setText(f"Street '{street_name}' added successfully")
            self.message_label.setStyleSheet("color: #00CC66;")
            self.street_input.clear()
            self.refresh_streets()
        except sqlite3.IntegrityError:
            self.message_label.setText(f"Street '{street_name}' already exists")
            self.message_label.setStyleSheet("color: #FF6B6B;")
        except Exception as e:
            self.message_label.setText(f"Error: {e}")
            self.message_label.setStyleSheet("color: #FF6B6B;")

    def delete_street(self):
        selected = self.street_list.currentItem()
        if not selected:
            self.message_label.setText("Please select a street to delete")
            self.message_label.setStyleSheet("color: #FF6B6B;")
            return

        street_name = selected.text()
        reply = QMessageBox.question(
            self, "Delete Street",
            f"Are you sure you want to delete '{street_name}'?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        try:
            conn = sqlite3.connect("streets.db")
            cursor = conn.cursor()
            cursor.execute("DELETE FROM streets WHERE name=?", (street_name,))
            conn.commit()
            conn.close()
            self.message_label.setText(f"Street '{street_name}' deleted successfully")
            self.message_label.setStyleSheet("color: #00CC66;")
            self.refresh_streets()
        except Exception as e:
            self.message_label.setText(f"Error: {e}")
            self.message_label.setStyleSheet("color: #FF6B6B;")

    def handle_keyboard_hide(self):
        self.ignore_focus = True
        self.keyboard.hide()
        QTimer.singleShot(100, self.reset_ignore_focus)

    def reset_ignore_focus(self):
        self.ignore_focus = False

    def on_focus_change(self, old, now):
        if self.ignore_focus or now == old:
            return

        if now == self.street_input:
            self.keyboard.set_target_widget(self.street_input)
            pos = self.street_input.mapToGlobal(QPoint(0, self.street_input.height()))
            self.keyboard.move(pos.x(), pos.y())
            self.keyboard.show()
            return

    
        if now is not None and self.keyboard.isAncestorOf(now):
            return

        if self.keyboard.isVisible():
            self.keyboard.hide()


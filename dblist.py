from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import sqlite3
import sys
import os

class DBList(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_dashboard = parent  
        self.setWindowTitle("Streets Database List")
        self.resize(720, 400)  
        self.db_list()
        self.load_styles()
        
        if parent:
            self.center_on_parent(parent)
        else:
            self.center()
        
        if parent:
            self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint)

    def center_on_parent(self, parent):
        """Center the window on the parent (dashboard)"""
        parent_rect = parent.card.geometry()
        parent_global_pos = parent.card.mapToGlobal(QPoint(0, 0))
        
        parent_center_x = parent_global_pos.x() + parent_rect.width() // 2
        parent_center_y = parent_global_pos.y() + parent_rect.height() // 2
        
        this_width = self.width()
        this_height = self.height()
        
        self.move(parent_center_x - this_width // 2, parent_center_y - this_height // 2)

    def center(self):
        """Center the window on the screen"""
        qr = self.frameGeometry()
        cp = QDesktopWidget().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def db_list(self):
       
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        
        self.main_panel = QFrame(self)
        self.main_panel.setObjectName("admin_panel")
        panel_layout = QVBoxLayout(self.main_panel)
        panel_layout.setContentsMargins(40, 40, 40, 40)
        panel_layout.setSpacing(20)
        
        
        title_label = QLabel("Streets Database Viewer")
        title_label.setObjectName("title_label")
        title_label.setAlignment(Qt.AlignCenter)
        panel_layout.addWidget(title_label)

        
        self.list_area = QFrame(self.main_panel)
        self.list_area.setObjectName("list_container")  
        list_layout = QVBoxLayout(self.list_area)
        
        
        self.street_list = QListWidget(self.list_area)
        self.street_list.setObjectName("street_list")
        self.street_list.itemDoubleClicked.connect(self.open_street_details)  
        list_layout.addWidget(self.street_list)
        panel_layout.addWidget(self.list_area)

        
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setObjectName("admin_message")  
        panel_layout.addWidget(self.status_label)
      
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(20)

        self.delete_button = QPushButton("Delete Street", self.main_panel)
        self.delete_button.setObjectName("delete_street_button")
        self.delete_button.setCursor(Qt.PointingHandCursor)
        self.delete_button.clicked.connect(self.delete_street)
        self.delete_button.setStyleSheet("background-color: #FF0000; color: white;")
        buttons_layout.addWidget(self.delete_button)
        
        
        
        self.open_button = QPushButton("Open Street", self.main_panel)
        self.open_button.setObjectName("open_street_button")
        self.open_button.setCursor(Qt.PointingHandCursor)
        self.open_button.clicked.connect(self.open_street_details)
        buttons_layout.addWidget(self.open_button)



        panel_layout.addLayout(buttons_layout)

        main_layout.addWidget(self.main_panel)
        
        
        self.load_streets()

    def load_styles(self):
        try:
            with open("design.css", "r") as file:
                style = file.read()
                self.setStyleSheet(style)
            
        except Exception as e:
            print(f"Error loading CSS: {str(e)}")
            self.status_label.setText(f"Error loading styles: {str(e)}")
            self.status_label.setStyleSheet("color: #FF6B6B;")

    def load_streets(self):
        try:
            conn = sqlite3.connect("streets.db")
            cursor = conn.cursor()
            
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='streets'")
            if not cursor.fetchone():
                self.status_label.setText("No streets database found. The list is empty.")
                self.status_label.setStyleSheet("color: #FF6B6B;")
                return
            
            
            cursor.execute("SELECT name FROM streets ORDER BY name")
            streets = cursor.fetchall()
            conn.close()
            
            
            self.street_list.clear()
            for street in streets:
                self.street_list.addItem(street[0])
                
            self.status_label.setText(f"Displaying {len(streets)} streets from database")
            self.status_label.setStyleSheet("color: #00CC66;")
            
        except Exception as e:
            self.status_label.setText(f"Error loading streets: {str(e)}")
            self.status_label.setStyleSheet("color: #FF6B6B;")

    def open_street_details(self):
        selected_items = self.street_list.selectedItems()
        if not selected_items:
            self.status_label.setText("Please select a street first")
            self.status_label.setStyleSheet("color: #FF6B6B;")
            return
            
        selected_street = selected_items[0].text()

        if self.parent_dashboard:
            try:
                
                self.parent_dashboard.load_street(selected_street)
                self.close() 
            except Exception as e:
                self.status_label.setText(f"Error opening street details: {str(e)}")
                self.status_label.setStyleSheet("color: #FF6B6B;")
        else:
            self.status_label.setText("No parent dashboard to load the street into.")
            self.status_label.setStyleSheet("color: #FF6B6B;")

    def delete_street(self):
        selected_items = self.street_list.selectedItems()
        if not selected_items:
            self.status_label.setText("Please select a street to delete.")
            self.status_label.setStyleSheet("color: #FF6B6B;")
            return
        
        selected_street = selected_items[0].text()

        confirm = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete the street '{selected_street}'?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if confirm == QMessageBox.Yes:
            try:
                conn = sqlite3.connect("streets.db")
                cursor = conn.cursor()
                cursor.execute("DELETE FROM streets WHERE name = ?", (selected_street,))
                conn.commit()
                conn.close()
                self.status_label.setText(f"Deleted street: {selected_street}")
                self.status_label.setStyleSheet("color: #00CC66;")
                self.load_streets()  
            except Exception as e:
                self.status_label.setText(f"Error deleting street: {str(e)}")
                self.status_label.setStyleSheet("color: #FF6B6B;")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DBList()
    window.show()
    sys.exit(app.exec_())
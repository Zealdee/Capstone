from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
import sys
from integrated_cam_out import cam_box1 
from updated_database import db_box     
import os

class dashboard_OUT(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ROSSES Dashboard")
        self.setGeometry(0, 0, 720, 400)
        self.initUI()
        self.center()
        self.logout_btn.clicked.connect(self.confirm_logout)

    def initUI(self):
        
        self.main_frame = QFrame(self)
        self.main_frame.setGeometry(0, 0, 720, 400)
        self.main_frame.setObjectName("main_frame")

        
        self.card = QFrame(self)
        self.card.setGeometry(210, 12, 320, 380)
        self.card.setObjectName("card_box")

       
        self.title = QLabel("ROSSES", self.card)
        self.title.setGeometry(-117, 16, 560, 30)
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setObjectName("card_title")

        
        self.subtitle = QLabel("Road Surface Severity Scanner", self.card)
        self.subtitle.setGeometry(-116, 44, 560, 30)
        self.subtitle.setAlignment(Qt.AlignCenter)
        self.subtitle.setObjectName("card_subtitle")

        self.prompt = QLabel("*Select the option you're looking for.*", self.card)
        self.prompt.setGeometry(-16, 80, 350, 30)
        self.prompt.setAlignment(Qt.AlignCenter)
        self.prompt.setObjectName("card_prompt")

        self.db_label = QLabel("DATABASE", self.card)
        self.db_label.setGeometry(-24, 116, 356, 30)  
        self.db_label.setAlignment(Qt.AlignCenter)
        self.db_label.setObjectName("db_label")

        self.db_desc = QLabel("Tap the Database to access data collections\n" "and reports gathered from the Camera.", self.card)
        self.db_desc.setGeometry(70, 148, 350, 30)  
        self.db_desc.setWordWrap(True)
        self.db_desc.setAlignment(Qt.AlignLeft)  
        self.db_desc.setObjectName("section_desc")

        self.db_icon = QLabel(self.card)
        try:
            self.db_icon.setPixmap(QPixmap("DBimage.png").scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        except:
            self.db_icon.setText("📊")  
        self.db_icon.setGeometry(32, 140, 430, 32)
        self.db_icon.setAlignment(Qt.AlignCenter)
        self.db_icon.setObjectName("db_icon")

        self.db_button = QPushButton("Go to DATABASE", self.card)
        self.db_button.setGeometry(48, 180, 232, 32)
        self.db_button.setObjectName("nav_button")
        self.db_button.clicked.connect(self.open_db)

        
        self.cam_label = QLabel("CAMERA", self.card)
        self.cam_label.setGeometry(-24, 224, 356, 30)
        self.cam_label.setAlignment(Qt.AlignCenter)
        self.cam_label.setObjectName("cam_label")

        self.cam_desc = QLabel("Tap the Camera to start collecting data\n" "on road damage for reports.", self.card)
        self.cam_desc.setGeometry(70, 256, 350, 30)  
        self.cam_desc.setWordWrap(True)
        self.cam_desc.setAlignment(Qt.AlignLeft)  
        self.cam_desc.setObjectName("section_desc")

        self.cam_icon = QLabel(self.card)
        try:
            self.cam_icon.setPixmap(QPixmap("CAMimage.png").scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        except:
            self.cam_icon.setText("📷")  
        self.cam_icon.setGeometry(30, 248, 430, 32)
        self.cam_icon.setAlignment(Qt.AlignCenter)
        self.cam_icon.setObjectName("cam_icon")

        self.cam_button = QPushButton("Go to CAMERA", self.card)
        self.cam_button.setGeometry(48, 288, 232, 32)
        self.cam_button.setObjectName("nav_button")
        self.cam_button.clicked.connect(self.open_cam)

        
        self.logout_btn = QPushButton("", self.main_frame)
        self.logout_btn.setObjectName("logout_btn")
        self.logout_btn.setGeometry(5, 5, 72, 72)

        
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 100))
        shadow.setOffset(0, 5)
        self.card.setGraphicsEffect(shadow)

        self.load_styles()

    def confirm_logout(self):
        reply = QMessageBox.question(
            self,
            "Logout Confirmation",
            "Are you sure you want to logout?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            try:
                from login import LoginApp  
                self.login = LoginApp()
                self.login.show()
                self.close()
            except ImportError:
                print("Login module not found. Closing application.")
                self.close()

    def load_styles(self):
        script_dir = os.path.dirname(os.path.realpath(__file__))
        css_path = os.path.join(script_dir, "design.css")

        with open(css_path, "r") as file:
            self.setStyleSheet(file.read())

    def center(self):
        qr = self.frameGeometry()
        cp = QDesktopWidget().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def open_db(self):
        try:
            from dblist import DBList
            self.db_list = DBList(parent=self)
            self.db_list.show()
        except Exception as e:
            print(f"Error opening street list: {str(e)}")
            QMessageBox.critical(
                self,
                "Error",
                f"Failed to open street list: {str(e)}",
                QMessageBox.Ok
            )

    def load_street(self, street_name):
        try:
            self.db_box = db_box(selected_street=street_name)
            self.db_box.show()
            self.close()
        except Exception as e:
            print(f"Error opening database for street {street_name}: {str(e)}")
            QMessageBox.critical(
                self,
                "Error",
                f"Failed to open database for street {street_name}: {str(e)}",
                QMessageBox.Ok
            )

    def open_cam(self):
        try:
            from updated_confirmbox import ConfirmBox
            self.confirm_box = ConfirmBox(parent=self)
            self.confirm_box.show()
        except Exception as e:
            print(f"Error opening street selection: {str(e)}")
            QMessageBox.critical(
                self,
                "Error", 
                f"Failed to open street selection: {str(e)}",
                QMessageBox.Ok
            )
        

    
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = dashboard_OUT()
    window.show()
    sys.exit(app.exec_())
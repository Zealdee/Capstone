from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import sys
import os
from damage_database import DamageDatabase

class CustomLineEdit(QLineEdit):
    def __init__(self, parent=None, icon_path=None):
        super().__init__(parent)
        self.showMaximized()
        self.icon_path = icon_path
        
    def paintEvent(self, event):
        super().paintEvent(event)
        if self.icon_path:
            painter = QPainter(self)
            pixmap = QPixmap(self.icon_path)
            
            scaled_pixmap = pixmap.scaled(20, 20, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            
            painter.drawPixmap(15, (self.height() - 20) // 2, scaled_pixmap)

class DamageTable(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("database_table")

        self.setColumnCount(4)  
        self.setHorizontalHeaderLabels(["Date", "Damage Type", "Estimated Damage", "Confidence"])

        self.setShowGrid(True)
        self.setGridStyle(Qt.SolidLine)
        self.setFocusPolicy(Qt.NoFocus)

        self.setEditTriggers(QTableWidget.NoEditTriggers)
        self.horizontalHeader().setStretchLastSection(True)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.verticalHeader().setVisible(False)

    def setItem(self, row, column, item):
        
        item.setTextAlignment(Qt.AlignCenter)
        super().setItem(row, column, item)  


class db_box(QWidget):
    def __init__(self, selected_street=None):
        super().__init__()
        self.selected_street = selected_street
        self.setWindowTitle(f"Database - {selected_street}" if selected_street else "Database")
        self.setGeometry(0, 0, 720, 400)
        self.damage_db = DamageDatabase()
        self.initUI()
        self.load_damage_records()

    def initUI(self):
       
        self.mainback = QFrame(self)
        self.mainback.setGeometry(0, 0, 720, 400)
        self.mainback.setObjectName("main_frame2")
        self.center()

        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(60)
        shadow.setOffset(0, 0)
        shadow.setColor(QColor(0, 0, 0, 120))

        self.db_box = QFrame(self)
        self.db_box.setGeometry(32, 16, 680, 372)
        self.db_box.setObjectName("DB_BOX")
        self.db_box.setGraphicsEffect(shadow)

        
        database_title = f"DATABASE - {self.selected_street}" if self.selected_street else "DATABASE"
        self.ROSSES_label = QLabel(database_title, self.db_box)
        self.ROSSES_label.setGeometry(80, 16, 520, 32)
        self.ROSSES_label.setAlignment(Qt.AlignCenter)
        self.ROSSES_label.setObjectName("ROSSES_Label")

        self.ROSSES_SUBlabel = QLabel("ROSSES", self.db_box)
        self.ROSSES_SUBlabel.setGeometry(308, 40, 495, 39)
        self.ROSSES_SUBlabel.setObjectName("ROSSES_SUBlabel")

        self.stats_label = QLabel("Total Records: 0", self.db_box)
        self.stats_label.setGeometry(24, 72, 300, 30)
        self.stats_label.setObjectName("stats_label")

        self.damage_table = DamageTable(self.db_box)
        self.damage_table.setGeometry(24, 96, 640, 216)

        self.refresh_btn = QPushButton("Refresh", self.db_box)
        self.refresh_btn.setGeometry(24, 320, 140, 40)
        self.refresh_btn.setObjectName("refresh_btn")
        self.refresh_btn.clicked.connect(self.load_damage_records)

        self.clear_btn = QPushButton("Clear Database", self.db_box)
        self.clear_btn.setGeometry(188, 320, 140, 40)
        self.clear_btn.setObjectName("clear_btn")
        self.clear_btn.clicked.connect(self.clear_database)

        self.Extract_btn = QPushButton("Export as CSV", self.db_box)
        self.Extract_btn.setGeometry(356, 320, 140, 40)
        self.Extract_btn.setObjectName("Extract_btn")
        self.Extract_btn.clicked.connect(self.export_csv_to_folder)

        self.stats_btn = QPushButton("Show Statistics", self.db_box)
        self.stats_btn.setGeometry(520, 320, 140, 40)
        self.stats_btn.setObjectName("stats_btn")
        self.stats_btn.clicked.connect(self.show_statistics)

        self.back_btn = QPushButton("", self.mainback)
        #self.back_btn.setGeometry(-30, -20, 80, 80)
        self.back_btn.setFixedSize(256, 256)
        self.back_btn.move(-136, -135)
        self.back_btn.setObjectName("backbutton2")
        self.back_btn.clicked.connect(self.back)

        self.load_styles()

    def load_damage_records(self):
        """Load damage records from database into the table"""
        try:

            all_records = self.damage_db.get_all_records()
            

            if self.selected_street:
                records = []
                for record in all_records:
                    date, damage_type, estimated_damage, confidence, street_name, timestamp = record
                    if street_name and street_name.lower() == self.selected_street.lower():
                        records.append(record)
            else:
                records = all_records

            self.stats_label.setText(f"Total Records: {len(records)}")
            
            self.damage_table.setRowCount(0)
            
            if not records:
                self.damage_table.setRowCount(1)
                no_data_message = f"No damage records found for {self.selected_street}" if self.selected_street else "No damage records found"
                no_data_item = QTableWidgetItem(no_data_message)
                no_data_item.setTextAlignment(Qt.AlignCenter)
                self.damage_table.setItem(0, 0, no_data_item)
                
                self.damage_table.setSpan(0, 0, 1, 4)
                return
            
            self.damage_table.setRowCount(len(records))
            
            for row, record in enumerate(records):
                date, damage_type, estimated_damage, confidence, street_name, timestamp = record

                confidence_text = f"{confidence*100:.1f}%"
                
                self.damage_table.setItem(row, 0, QTableWidgetItem(date))
                self.damage_table.setItem(row, 1, QTableWidgetItem(damage_type))
                self.damage_table.setItem(row, 2, QTableWidgetItem(estimated_damage))
                self.damage_table.setItem(row, 3, QTableWidgetItem(confidence_text))
                
        except Exception as e:
            print(f"Error loading damage records: {e}")
            self.stats_label.setText("Error loading records")

    def export_csv_to_folder(self):
        """Export damage records to CSV file in a selected folder"""
        try:
            folder_path = QFileDialog.getExistingDirectory(
                self,
                "Select Export Folder",
                os.path.expanduser("~"), 
                QFileDialog.ShowDirsOnly
            )
            
            if not folder_path:  
                return
            
            all_records = self.damage_db.get_all_records()
            
            if self.selected_street:
                records_to_export = []
                for record in all_records:
                    date, damage_type, estimated_damage, confidence, street_name, timestamp = record
                    if street_name and street_name.lower() == self.selected_street.lower():
                        records_to_export.append(record)
            else:
                records_to_export = all_records
            
            if not records_to_export:
                QMessageBox.information(
                    self,
                    "No Data",
                    f"No records found to export{' for ' + self.selected_street if self.selected_street else ''}.",
                    QMessageBox.Ok
                )
                return
            
            import datetime
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            if self.selected_street:
                filename = f"damage_records_{self.selected_street.replace(' ', '_')}_{timestamp}.csv"
            else:
                filename = f"damage_records_{timestamp}.csv"
            
            file_path = os.path.join(folder_path, filename)
            
            import csv
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                if self.selected_street:
                    writer.writerow([f"Damage Records for {self.selected_street}"])
                    writer.writerow([])  
                
                writer.writerow(["Date", "Damage Type", "Estimated Damage", "Confidence (%)", "Street", "Timestamp"])
                
                for record in records_to_export:
                    date, damage_type, estimated_damage, confidence, street_name, timestamp = record
                    confidence_percent = f"{confidence*100:.1f}"
                    street_text = street_name if street_name else "Unknown"
                    writer.writerow([date, damage_type, estimated_damage, confidence_percent, street_text, timestamp])
            
            QMessageBox.information(
                self,
                "Export Successful",
                f"Database exported successfully!\n\nFile: {filename}\nLocation: {folder_path}\n\nRecords exported: {len(records_to_export)}",
                QMessageBox.Ok
            )
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "Export Error",
                f"Failed to export database: {str(e)}",
                QMessageBox.Ok
            )

    def export_csv(self):
        """Export damage records to CSV file (original method for backward compatibility)"""
        try:
            filename = self.damage_db.export_to_csv()
            
            QMessageBox.information(
                self,
                "Export Successful",
                f"Database exported to: {filename}",
                QMessageBox.Ok
            )
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "Export Error",
                f"Failed to export database: {str(e)}",
                QMessageBox.Ok
            )

    def clear_database(self):
        """Clear damage records from database"""
        clear_message = f"Are you sure you want to delete ALL damage records for {self.selected_street}?\nThis action cannot be undone!" if self.selected_street else "Are you sure you want to delete ALL damage records?\nThis action cannot be undone!"
        
        reply = QMessageBox.question(
            self,
            "Clear Database",
            clear_message,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                import sqlite3
                conn = sqlite3.connect(self.damage_db.db_path)
                cursor = conn.cursor()
                
                if self.selected_street:
                    
                    cursor.execute('DELETE FROM damage_records WHERE LOWER(street_name) = LOWER(?)', (self.selected_street,))
                else:
                    cursor.execute('DELETE FROM damage_records')
                    
                conn.commit()
                conn.close()
                
                
                self.load_damage_records()
                
                success_message = f"All damage records for {self.selected_street} have been deleted." if self.selected_street else "All damage records have been deleted."
                QMessageBox.information(
                    self,
                    "Database Cleared",
                    success_message,
                    QMessageBox.Ok
                )
                
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Clear Error",
                    f"Failed to clear database: {str(e)}",
                    QMessageBox.Ok
                )

    def show_statistics(self):
        """Show database statistics"""
        try:
            stats = self.damage_db.get_statistics()
            
            # Create statistics text
            if self.selected_street:
                stats_text = f"""Database Statistics for {self.selected_street}:

Total Records: {len([r for r in self.damage_db.get_all_records() if r[4] and r[4].lower() == self.selected_street.lower()])}

"""
            else:
                stats_text = f"""Database Statistics:

Total Records: {stats['total_count']}

"""
            
            stats_text += "Damage Types:\n"
            for damage_type, count in stats['damage_types']:
                stats_text += f"  • {damage_type}: {count}\n"
            
            stats_text += "\nSeverity Levels:\n"
            for severity, count in stats['severity_levels']:
                stats_text += f"  • {severity}: {count}\n"
            
            if stats['recent_activity']:
                stats_text += "\nRecent Activity (Last 7 days):\n"
                for date, count in stats['recent_activity']:
                    stats_text += f"  • {date}: {count}\n"
            
            # Show statistics dialog
            title = f"Database Statistics - {self.selected_street}" if self.selected_street else "Database Statistics"
            QMessageBox.information(
                self,
                title,
                stats_text,
                QMessageBox.Ok
            )
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "Statistics Error",
                f"Failed to generate statistics: {str(e)}",
                QMessageBox.Ok
            )

    def load_styles(self):
        try:
            with open("design.css", "r") as file:
                self.setStyleSheet(file.read())
        except Exception as e:
            print(f"Error loading CSS: {str(e)}")

    def center(self):
        qr = self.frameGeometry()
        cp = QDesktopWidget().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def back(self):
        from update_dashboard import dashboard_OUT  
        self.close()  
        self.back_function = dashboard_OUT()  
        self.back_function.show()  

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = db_box()
    window.show()
    window.showMaximized()
    sys.exit(app.exec_())
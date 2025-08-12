import sqlite3
import os
import hashlib
import time
from datetime import datetime
import numpy as np

class DamageDatabase:
    def __init__(self, db_path="damage_records.db"):
        self.db_path = db_path
        self.init_database()
        
    def init_database(self):
        """Initialize the database and create tables if they don't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS damage_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                date TEXT NOT NULL,
                damage_type TEXT NOT NULL,
                confidence REAL NOT NULL,
                bbox_x INTEGER NOT NULL,
                bbox_y INTEGER NOT NULL,
                bbox_width INTEGER NOT NULL,
                bbox_height INTEGER NOT NULL,
                area_pixels INTEGER NOT NULL,
                estimated_damage TEXT NOT NULL,
                street_name TEXT,
                frame_hash TEXT UNIQUE NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_frame_hash ON damage_records(frame_hash)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_timestamp ON damage_records(timestamp)
        ''')
        
        conn.commit()
        conn.close()
        
    def generate_frame_hash(self, bbox, frame_region, timestamp):
        """Generate a unique hash for the detected damage region"""
        
        hash_data = f"{bbox[0]}-{bbox[1]}-{bbox[2]}-{bbox[3]}-{timestamp[:16]}"  
        
        
        if frame_region is not None:
            
            region_sample = frame_region[::10, ::10]  
            hash_data += str(np.sum(region_sample))
            
        return hashlib.md5(hash_data.encode()).hexdigest()
    
    def is_duplicate_damage(self, frame_hash, bbox, threshold_distance=50):
        """Check if similar damage already exists in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        
        cursor.execute('SELECT id FROM damage_records WHERE frame_hash = ?', (frame_hash,))
        if cursor.fetchone():
            conn.close()
            return True
        
        
        recent_time = time.time() - 30  
        recent_timestamp = datetime.fromtimestamp(recent_time).strftime('%Y-%m-%d %H:%M:%S')
        
        cursor.execute('''
            SELECT bbox_x, bbox_y, bbox_width, bbox_height 
            FROM damage_records 
            WHERE timestamp > ? 
        ''', (recent_timestamp,))
        
        recent_bboxes = cursor.fetchall()
        conn.close()
        
        
        x1, y1, x2, y2 = bbox
        center_x, center_y = (x1 + x2) / 2, (y1 + y2) / 2
        
        for old_bbox in recent_bboxes:
            old_x, old_y, old_w, old_h = old_bbox
            old_center_x = old_x + old_w / 2
            old_center_y = old_y + old_h / 2
            
           
            distance = np.sqrt((center_x - old_center_x)**2 + (center_y - old_center_y)**2)
            
            if distance < threshold_distance:
                return True
                
        return False
    
    def estimate_damage_severity(self, area_pixels, confidence):
        """Estimate damage severity based on area and confidence"""
        
        
        if area_pixels < 1000:
            if confidence > 0.8:
                return "Small"
            else:
                return "Minor"
        elif area_pixels < 5000:
            if confidence > 0.7:
                return "Medium"
            else:
                return "Small"
        elif area_pixels < 15000:
            if confidence > 0.6:
                return "Large"
            else:
                return "Medium"
        else:
            return "Severe"
    
    def add_damage_record(self, damage_type, confidence, bbox, frame_region=None, street_name=None):
        """Add a new damage record to the database"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        date = datetime.now().strftime('%Y-%m-%d')
        
   
        frame_hash = self.generate_frame_hash(bbox, frame_region, timestamp)
        
        
        if self.is_duplicate_damage(frame_hash, bbox):
            return False, "Duplicate damage detected - not cataloged"
        
        
        x1, y1, x2, y2 = bbox
        area_pixels = (x2 - x1) * (y2 - y1)
        estimated_damage = self.estimate_damage_severity(area_pixels, confidence)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO damage_records 
                (timestamp, date, damage_type, confidence, bbox_x, bbox_y, 
                 bbox_width, bbox_height, area_pixels, estimated_damage, 
                 street_name, frame_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                timestamp, date, damage_type, confidence,
                int(x1), int(y1), int(x2-x1), int(y2-y1),
                area_pixels, estimated_damage, street_name, frame_hash
            ))
            
            conn.commit()
            record_id = cursor.lastrowid
            conn.close()
            
            return True, f"Damage cataloged (ID: {record_id})"
            
        except sqlite3.IntegrityError:
            return False, "Duplicate damage detected - not cataloged"
        except Exception as e:
            return False, f"Database error: {str(e)}"
    
    def get_all_records(self):
        """Get all damage records from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT date, damage_type, estimated_damage, confidence, street_name, timestamp
            FROM damage_records 
            ORDER BY timestamp DESC
        ''')
        
        records = cursor.fetchall()
        conn.close()
        return records
    
    def get_records_by_date(self, date):
        """Get damage records for a specific date"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT date, damage_type, estimated_damage, confidence, street_name, timestamp
            FROM damage_records 
            WHERE date = ?
            ORDER BY timestamp DESC
        ''', (date,))
        
        records = cursor.fetchall()
        conn.close()
        return records
    
    def export_to_csv(self, filename=None):
        """Export all records to CSV file"""
        if filename is None:
            filename = f"damage_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        import csv
        
        records = self.get_all_records()
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            
            writer.writerow(['Date', 'Damage Type', 'Estimated Damage', 'Confidence (%)', 'Street Name', 'Timestamp'])
            
            
            for record in records:
                confidence_pct = f"{record[3]*100:.1f}%"
                writer.writerow([
                    record[0],  
                    record[1], 
                    record[2],  
                    confidence_pct,  
                    record[4] or 'Unknown',  
                    record[5]   
                ])
        
        return filename
    
    def get_statistics(self):
        """Get database statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
       
        cursor.execute('SELECT COUNT(*) FROM damage_records')
        total_count = cursor.fetchone()[0]
        
        
        cursor.execute('''
            SELECT damage_type, COUNT(*) 
            FROM damage_records 
            GROUP BY damage_type 
            ORDER BY COUNT(*) DESC
        ''')
        damage_type_counts = cursor.fetchall()
        
       
        cursor.execute('''
            SELECT estimated_damage, COUNT(*) 
            FROM damage_records 
            GROUP BY estimated_damage 
            ORDER BY COUNT(*) DESC
        ''')
        severity_counts = cursor.fetchall()
        
       
        cursor.execute('''
            SELECT date, COUNT(*) 
            FROM damage_records 
            WHERE date >= date('now', '-7 days')
            GROUP BY date 
            ORDER BY date DESC
        ''')
        recent_counts = cursor.fetchall()
        
        conn.close()
        
        return {
            'total_count': total_count,
            'damage_types': damage_type_counts,
            'severity_levels': severity_counts,
            'recent_activity': recent_counts
        }
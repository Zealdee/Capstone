from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import cv2
import sys
import os
import numpy as np
import time
import threading
import queue
from ultralytics import YOLO
from damage_database import DamageDatabase


try:
    from picamera2 import Picamera2
    from libcamera import controls
    PICAMERA_AVAILABLE = True
    print("PiCamera2 library found - will use Raspberry Pi camera")
except ImportError:
    PICAMERA_AVAILABLE = False
    print("PiCamera2 not found - will use USB/webcam")


try:
    import RPi.GPIO as GPIO
    RPI_GPIO_AVAILABLE = True
except ImportError:
    RPI_GPIO_AVAILABLE = False


class FrameProcessor:
    def __init__(self, model_path="best_ncnn_model", min_thresh=0.5, skip_frames=0, 
                 use_threading=True, buffer_size=2):
        # Configuration
        self.model_path = model_path
        self.min_thresh = min_thresh
        self.skip_frames = skip_frames
        self.use_threading = use_threading
        self.buffer_size = buffer_size
        self.frame_count = 0
        self.running = True
        
        
        self.damage_translation = {
            'C01defect': 'Potholes',
            'C02defect': 'Alligator Cracks', 
            'C12defect': 'Cracks',
            'c01defect': 'Potholes',  
            'c02defect': 'Alligator Cracks',
            'c12defect': 'Cracks'
        }
        
        
        self.fps_avg_len = 30
        self.frame_rate_buffer = []
        self.avg_frame_rate = 0
        self.processing_times = []
        
        
        if os.path.exists(model_path):
            try:
                self.model = YOLO(model_path, task='detect')
                self.labels = self.model.names
                self.model_loaded = True
                print(f"YOLO model loaded successfully from {model_path}")
            except Exception as e:
                print(f"Error loading YOLO model: {e}")
                self.model_loaded = False
        else:
            print(f"Model path '{model_path}' not found. Running without detection.")
            self.model_loaded = False
        
        
        self.bbox_colors = [
            (164,120,87), (68,148,228), (93,97,209), (178,182,133), 
            (88,159,106), (96,202,231), (159,124,168), (169,162,241), 
            (98,118,150), (172,176,184)
        ]
        
       
        if self.use_threading and self.model_loaded:
            self.frame_queue = queue.Queue(maxsize=buffer_size)
            self.result_queue = queue.Queue(maxsize=buffer_size)
            self.detection_thread = threading.Thread(target=self._detection_worker, daemon=True)
            self.detection_thread.start()
    
    def translate_damage_type(self, damage_code):
        """Translate machine code to human readable damage type"""
        return self.damage_translation.get(damage_code, damage_code)
    
    def _detection_worker(self):
        """Worker thread for processing frames"""
        while self.running:
            try:
                frame = self.frame_queue.get(timeout=1.0)
                t_start = time.perf_counter()
                
                
                results = self.model(frame, verbose=False)
                
               
                self.result_queue.put((frame, results))
                
                t_end = time.perf_counter()
                self.processing_times.append(t_end - t_start)
                if len(self.processing_times) > self.fps_avg_len:
                    self.processing_times.pop(0)
                
                self.frame_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error in detection thread: {e}")
    
    def process_frame(self, frame):
        """Process a single frame, with or without threading"""
        if not self.model_loaded:
            return frame, None, 0
            
        self.frame_count += 1
        
        
        if self.skip_frames > 0 and self.frame_count % (self.skip_frames + 1) != 1:
            return frame, None, 0
        
        if self.use_threading:
            
            try:
                self.frame_queue.put(frame, block=False)
                
                
                try:
                    orig_frame, results = self.result_queue.get(block=False)
                    self.result_queue.task_done()
                    return orig_frame, results, len(results[0].boxes)
                except queue.Empty:
                    
                    return frame, None, 0
            except queue.Full:
               
                return frame, None, 0
        else:
            
            t_start = time.perf_counter()
            results = self.model(frame, verbose=False)
            t_end = time.perf_counter()
            
           
            self.processing_times.append(t_end - t_start)
            if len(self.processing_times) > self.fps_avg_len:
                self.processing_times.pop(0)
                
            return frame, results, len(results[0].boxes)
    
    def visualize_results(self, frame, results):
        """Draw bounding boxes and labels on the frame"""
        if results is None or not self.model_loaded:
            return frame, 0
        
        detections = results[0].boxes
        object_count = 0
        
        for i in range(len(detections)):
            xyxy_tensor = detections[i].xyxy.cpu()
            xyxy = xyxy_tensor.numpy().squeeze()
            classidx = int(detections[i].cls.item())
            classname = self.labels[classidx]
            conf = detections[i].conf.item()
            
            if conf > self.min_thresh:
               
                readable_name = self.translate_damage_type(classname)
                
                xmin, ymin, xmax, ymax = xyxy.astype(int)
                color = self.bbox_colors[classidx % len(self.bbox_colors)]
                
                
                cv2.rectangle(frame, (xmin, ymin), (xmax, ymax), color, 2)
                
                label = f'{readable_name}: {int(conf*100)}%'
                labelSize, baseLine = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                label_ymin = max(ymin, labelSize[1] + 10)
                cv2.rectangle(frame, (xmin, label_ymin-labelSize[1]-10),
                             (xmin+labelSize[0], label_ymin+baseLine-10), 
                             color, cv2.FILLED)
                cv2.putText(frame, label, (xmin, label_ymin-7),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
                object_count += 1
        
        return frame, object_count
    
    def update_fps(self, frame_time):
        """Update FPS calculation"""
        frame_rate_calc = 1 / frame_time if frame_time > 0 else 0
        
        if len(self.frame_rate_buffer) >= self.fps_avg_len:
            self.frame_rate_buffer.pop(0)
        self.frame_rate_buffer.append(frame_rate_calc)
        self.avg_frame_rate = np.mean(self.frame_rate_buffer)
        
        
        avg_processing_time = np.mean(self.processing_times) if self.processing_times else 0
        return self.avg_frame_rate, avg_processing_time
    
    def stop(self):
        """Clean up resources"""
        self.running = False
        if self.use_threading and hasattr(self, 'detection_thread') and self.detection_thread.is_alive():
            self.detection_thread.join(timeout=1.0)


class cam_box1(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ROSSES - Camera Detection (Raspberry Pi)")
        self.setGeometry(0, 0, 640, 400)
        self.selected_street = self.get_selected_street()
        self.initUI()


        
        self.picamera = None
        self.capture = None
        self.use_picamera = PICAMERA_AVAILABLE
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)
        
        self.frame_processor = None
        self.detection_enabled = False
        self.damage_db = DamageDatabase()
        
        
        self.fps_counter = 0
        self.fps_timer = time.time()
        self.object_count = 0
        self.cataloged_count = 0
        
        #
        self.last_detections = []
        self.detection_cooldown = {}  
        
        
        self.confirm_box_instance = None
        
        
        QTimer.singleShot(500, self.start_camera)  

    def get_selected_street(self):
        """Read the selected street from the temporary file if it exists"""
        try:
            if os.path.exists("selected_street.txt"):
                with open("selected_street.txt", "r") as f:
                    return f.read().strip()
        except Exception as e:
            print(f"Error reading selected street: {str(e)}")
        return "No street selected"

    def initUI(self):
       
        self.setFixedSize(640, 400)
        
        
        self.video_label = QLabel(self)
        self.video_label.setGeometry(0, 0, 700, 400)
        self.video_label.setScaledContents(True)
        self.video_label.setStyleSheet("background-color: black;")

        
        self.back_button = QPushButton("✕", self)
        self.back_button.setGeometry(590, 10, 40, 40)
        self.back_button.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 255, 255, 100);
                border: 2px solid rgba(255, 255, 255, 150);
                border-radius: 20px;
                color: white;
                font-size: 18px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(255, 0, 0, 150);
                border: 2px solid rgba(255, 0, 0, 200);
            }
            QPushButton:pressed {
                background-color: rgba(200, 0, 0, 200);
            }
        """)
        self.back_button.clicked.connect(self.back)
        
        self.center()

    def center(self):
        qr = self.frameGeometry()
        cp = QDesktopWidget().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def back(self):
        
        self.stop_camera()
        self.stop_detection()
        
        try:
            
            confirmbox_active = os.path.exists("confirmbox_ref.txt")
            
            if confirmbox_active:
                
                try:
                    os.remove("confirmbox_ref.txt")
                except:
                    pass
                
            
                from updated_confirmbox import ConfirmBox
                
          
                try:
                    from update_dashboard import dashboard_OUT
                    dashboard_instance = dashboard_OUT()
                    self.confirm_box_instance = ConfirmBox(parent=dashboard_instance)
                except:
                    self.confirm_box_instance = ConfirmBox()

                self.cleanup()
                self.close()
                
                self.confirm_box_instance.show()
                
            else:
               
                try:
                    from update_dashboard import dashboard_OUT
                    self.dash_instance = dashboard_OUT()
                    self.dash_instance.show()
                    self.cleanup()
                    self.close()
                except ImportError:
                    print("Could not import dashboard module. Just closing the camera.")
                    self.cleanup()
                    self.close()
                    
        except Exception as e:
            print(f"Error going back: {str(e)}")
            import traceback
            print(traceback.format_exc())
            
           
            self.cleanup()
            self.close()

    def cleanup(self):
        """Clean up temporary files and resources"""
       
        self.stop_detection()
        
       
        if os.path.exists("selected_street.txt"):
            try:
                os.remove("selected_street.txt")
            except:
                pass

    def start_camera(self):
        """Start camera - prioritize Pi Camera if available"""
        success = False
        
        if self.use_picamera and PICAMERA_AVAILABLE:
            try:
                print("Initializing Raspberry Pi Camera...")
                
                self.picamera = Picamera2()
                
                
                config = self.picamera.create_preview_configuration(
                    main={"size": (640, 480), "format": "YUV420"}
                )
                self.picamera.configure(config)
                
                
                self.picamera.set_controls({

                    "AeEnable": True, 
                    "AwbEnable": True,  
                })
                
               
                self.picamera.start()
                
                
                time.sleep(2)
                
                success = True
                print("✓ Raspberry Pi Camera initialized successfully")
                
            except Exception as e:
                print(f"✗ Failed to initialize Pi Camera: {e}")
                print("Falling back to USB camera...")
                self.use_picamera = False
                if self.picamera:
                    try:
                        self.picamera.stop()
                        self.picamera.close()
                    except:
                        pass
                    self.picamera = None
        
       
        if not success:
            try:
                print("Initializing USB/Webcam...")
                self.capture = cv2.VideoCapture(0)
                
                if not self.capture.isOpened():
                    print("Camera 0 failed, trying other indices...")
                
                    for i in range(1, 5):
                        self.capture = cv2.VideoCapture(i)
                        if self.capture.isOpened():
                            print(f"✓ Using camera at index {i}")
                            break
                    else:
                        print("✗ No camera found.")
                        return

 
                self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                self.capture.set(cv2.CAP_PROP_FPS, 30)

               
                self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                
                success = True
                print("✓ USB Camera initialized successfully")
                
            except Exception as e:
                print(f"✗ Failed to initialize USB camera: {e}")
                return

        if success:
            self.start_detection()
            
            self.timer.start(50) 
            print("Camera and detection started automatically")

    def stop_camera(self):
        """Stop camera and clean up resources"""
        self.timer.stop()
        
       
        if self.picamera is not None:
            try:
                self.picamera.stop()
                self.picamera.close()
                print("Pi Camera stopped")
            except Exception as e:
                print(f"Error stopping Pi Camera: {e}")
            finally:
                self.picamera = None
        
      
        if self.capture is not None:
            try:
                self.capture.release()
                print("USB Camera stopped")
            except Exception as e:
                print(f"Error stopping USB Camera: {e}")
            finally:
                self.capture = None

        self.video_label.clear()  
        
        
        self.stop_detection()
        print("Camera and detection stopped")

    def start_detection(self):
        """Initialize and start YOLO detection"""
        try:
            
            self.frame_processor = FrameProcessor(
                model_path="best_ncnn_model",
                min_thresh=0.5,
                skip_frames=0,  
                use_threading=True,
                buffer_size=0  
            )
            
            if self.frame_processor.model_loaded:
                self.detection_enabled = True
                print("✓ YOLO detection started successfully")
            else:
                print("✗ Failed to load YOLO model")
                
        except Exception as e:
            print(f"✗ Error starting detection: {e}")

    def stop_detection(self):
        """Stop YOLO detection"""
        if self.frame_processor:
            self.frame_processor.stop()
            self.frame_processor = None
        
        self.detection_enabled = False
        print("YOLO detection stopped")

    def process_detections_for_database(self, frame, results):
        """Process detection results and catalog damage to database"""
        if results is None or not self.frame_processor.model_loaded:
            return
        
        detections = results[0].boxes
        current_time = time.time()
        
        for i in range(len(detections)):
            xyxy_tensor = detections[i].xyxy.cpu()
            xyxy = xyxy_tensor.numpy().squeeze()
            classidx = int(detections[i].cls.item())
            classname = self.frame_processor.labels[classidx]
            conf = detections[i].conf.item()
            
            if conf > self.frame_processor.min_thresh:
                
                readable_damage_type = self.frame_processor.translate_damage_type(classname)
                
                
                cooldown_key = f"{readable_damage_type}_{int(xyxy[0]/50)}_{int(xyxy[1]/50)}"  
                
                if cooldown_key in self.detection_cooldown:
                    if current_time - self.detection_cooldown[cooldown_key] < 5.0:  
                        continue
                
                
                x1, y1, x2, y2 = xyxy.astype(int)
                frame_region = frame[y1:y2, x1:x2] if y1 < y2 and x1 < x2 else None
                
                
                success, message = self.damage_db.add_damage_record(
                    damage_type=readable_damage_type,  
                    confidence=conf,
                    bbox=(x1, y1, x2, y2),
                    frame_region=frame_region,
                    street_name=self.selected_street if self.selected_street != "No street selected" else None
                )
                
                if success:
                    self.cataloged_count += 1
                    self.detection_cooldown[cooldown_key] = current_time
                    print(f"✓ {message} ({readable_damage_type}) - Total cataloged: {self.cataloged_count}")

    def get_frame(self):
        """Get frame from either Pi Camera or USB camera"""
        frame = None
        
        if self.use_picamera and self.picamera is not None:
            try:
                
                frame_array = self.picamera.capture_array()
                if frame_array is not None:
                    
                    frame = cv2.cvtColor(frame_array, cv2.COLOR_YUV2BGR_I420)
                    
                    if frame.shape[0] > 400:
                        y_start = (frame.shape[0] - 400) // 2
                        frame = frame[y_start:y_start + 400, :]
            except Exception as e:
                print(f"Error capturing Pi Camera frame: {e}")
                frame = None
        
        elif self.capture is not None and self.capture.isOpened():
            try:
                
                ret, frame = self.capture.read()
                if not ret:
                    frame = None
            except Exception as e:
                print(f"Error capturing USB camera frame: {e}")
                frame = None
        
        return frame

    def update_frame(self):
        """Update video frame with detection overlay"""
        frame = self.get_frame()
        
        if frame is not None:
            
            frame = cv2.resize(frame, (640, 400))
            
            
            processed_frame = frame.copy()
            
            if self.detection_enabled and self.frame_processor:
                t_start = time.perf_counter()
            
                
                orig_frame, results, detection_count = self.frame_processor.process_frame(frame.copy())
                
               
                self.process_detections_for_database(frame, results)
                
                
                processed_frame, object_count = self.frame_processor.visualize_results(processed_frame, results)
                self.object_count = object_count
                
                
                t_end = time.perf_counter()
                fps, model_time = self.frame_processor.update_fps(t_end - t_start)
                
                
                cv2.putText(processed_frame, f'Objects: {object_count} | Cataloged: {self.cataloged_count} | FPS: {fps:.1f}', 
                            (10, 380), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
                
                
                camera_type = "Pi Camera" if self.use_picamera else "USB Camera"
                cv2.putText(processed_frame, camera_type, 
                            (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                
                
                if self.selected_street != "No street selected":
                    cv2.putText(processed_frame, f"Street: {self.selected_street}", 
                                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            
            frame_rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
            h, w, ch = frame_rgb.shape
            bytes_per_line = ch * w
            qt_image = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(qt_image)
            self.video_label.setPixmap(pixmap)

    def closeEvent(self, event):
        """Clean up when window is closed"""
        self.stop_camera()
        self.cleanup()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = cam_box1()
    window.show()
    window.showMaximized()
    sys.exit(app.exec_())
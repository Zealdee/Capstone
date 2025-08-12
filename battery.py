import tkinter as tk
from tkinter import ttk
from adafruit_ads1x15.ads1115 import ADS1115
from adafruit_ads1x15.analog_in import AnalogIn
from adafruit_ina219 import INA219
import board
import busio
import threading
import time

divider_ratios = [0.4125, 0.248, 0.1803, 0.1304]

def voltage_to_percentage(v):
    if v >= 4.2:
        return 100
    elif v <= 3.0:
        return 0
    else:
        return int((v - 3.0) / (4.2 - 3.0) * 100)

class BatteryBubbleApp:
    def __init__(self, root):
        self.root = root
        self.root.overrideredirect(True) 
        self.root.attributes("-topmost", True)  
        self.full_view = False
        

        # Position: bottom right corner
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        self.root.geometry(f"+{screen_width - 80}+{screen_height - 120}")

        i2c = busio.I2C(board.SCL, board.SDA)
        self.ads = ADS1115(i2c)
        self.channels = [AnalogIn(self.ads, getattr(ADS1115, f"P{i}")) for i in range(4)]
        self.ina = INA219(i2c)

        self.bubble_frame = tk.Frame(root, bg="#0084ff", bd=0, highlightthickness=0)
        self.bubble_frame.pack()

        self.bubble_button = tk.Button(
            self.bubble_frame,
            text="??",
            font=("Arial", 24),
            width=2,
            height=1,
            bg="#0084ff",
            fg="white",
            bd=0,
            relief="flat",
            command=self.toggle_view
        )
        self.bubble_button.pack()

        self.panel = tk.Toplevel(root)
        self.panel.title("Battery Monitor")
        self.panel.geometry("320x280")
        self.panel.protocol("WM_DELETE_WINDOW", self.toggle_view)
        self.panel.withdraw()

        self.panel.attributes("-topmost", True)

        self.battery_bars = []
        self.battery_labels = []
        for i in range(4):
            label = ttk.Label(self.panel, text=f"Battery {i+1}:")
            label.grid(row=i, column=0, padx=10, pady=5, sticky='w')

            bar = ttk.Progressbar(self.panel, orient='horizontal', length=180, mode='determinate', maximum=100)
            bar.grid(row=i, column=1, padx=5, pady=5)
            self.battery_bars.append(bar)

            percent = ttk.Label(self.panel, text="0%")
            percent.grid(row=i, column=2)
            self.battery_labels.append(percent)

        self.current_label = ttk.Label(self.panel, text="Current: 0.0 mA")
        self.current_label.grid(row=4, column=0, columnspan=3, pady=(10, 0), sticky='w')

        self.total_voltage_label = ttk.Label(self.panel, text="Total Voltage: 0.00 V")
        self.total_voltage_label.grid(row=5, column=0, columnspan=3, pady=(5, 10), sticky='w')

        close_button = tk.Button(self.panel, text="Minimize", command=self.toggle_view)
        close_button.grid(row=6, column=0, columnspan=3, pady=10)

        self.running = True
        self.update_thread = threading.Thread(target=self.update_loop)
        self.update_thread.daemon = True
        self.update_thread.start()

    def read_data(self):
        raw_voltages = [chan.voltage for chan in self.channels]
        corrected = [raw / ratio for raw, ratio in zip(raw_voltages, divider_ratios)]

        v1 = corrected[0]
        v2 = corrected[1] - v1
        v3 = corrected[2] - corrected[1]
        v4 = corrected[3] - corrected[2]
        cells = [v1, v2, v3, v4]

        current = self.ina.current
        total_voltage = self.ina.bus_voltage + (self.ina.shunt_voltage / 1000)

        return cells, current, total_voltage

    def update_gui(self, percentages, current, totalV):
        for i in range(4):
            self.battery_bars[i]['value'] = percentages[i]
            self.battery_labels[i]['text'] = f"{percentages[i]}%"

        self.current_label['text'] = f"Current: {current:.1f} mA"
        self.total_voltage_label['text'] = f"Total Voltage: {totalV:.2f} V"

    def update_loop(self):
        while self.running:
            try:
                voltages, current, totalV = self.read_data()
                percentages = [voltage_to_percentage(v) for v in voltages]
                if self.full_view:
                    self.root.after(0, self.update_gui, percentages, current, totalV)
            except Exception as e:
                print("Sensor read error:", e)
            time.sleep(1)

    def toggle_view(self):
        self.full_view = not self.full_view
        if self.full_view:
            self.panel.deiconify()
        else:
            self.panel.withdraw()

    def on_close(self):
        self.running = False
        self.root.destroy()
        self.panel.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = BatteryBubbleApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
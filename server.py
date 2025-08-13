from flask import Flask, render_template
import serial
import json
import threading
from datetime import datetime
import time
from flask_cors import CORS
import asyncio
import websockets
import os
from collections import deque
from leak_predictor import LeakPredictor
import sys

MAX_LOG_ENTRIES = 500
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(_file_)), 'sensor_logs.json')

app = Flask(_name_, static_folder='static')
CORS(app)

latest_data = {}
historical_data = {
    'timestamps': [],
    'temperature': [],
    'pressure': [],
    'flow': [],
    'water_flow': []
}

sensor_logs = deque(maxlen=MAX_LOG_ENTRIES)

def ensure_log_file():
    try:
        if not os.path.exists(LOG_FILE):
            with open(LOG_FILE, 'w') as f:
                json.dump([], f)
            print(f"Created new log file: {LOG_FILE}")
    except Exception as e:
        print(f"Error creating log file: {e}")

def parse_serial_data(line):
    data = {}
    try:
        if "---- SENSOR DATA ----" in line:
            return None
        if "Temperature:" in line:
            val = line.split(": ")[1].strip()
            if val != "N/A":
                data["temperature"] = val.replace(" °C", "")
            else:
                data["temperature"] = "N/A"
        elif "Pressure:" in line:
            val = line.split(": ")[1].strip()
            if val != "N/A":
                data["pressure"] = val.replace(" hPa", "")
            else:
                data["pressure"] = "N/A"
        elif "Flow rate:" in line:
            val = line.split(": ")[1].strip()
            flow_val = val.replace(" L/min", "")
            data["flow"] = flow_val
            data["water_flow"] = flow_val
        elif "Total volume:" in line:
            val = line.split(": ")[1].strip()
            data["total_volume"] = val.replace(" L", "")
        elif "Moisture:" in line:
            data["moisture"] = line.split(": ")[1].strip()
        elif "Sound detected:" in line:
            data["sound"] = line.split(": ")[1].strip()
    except Exception as e:
        print(f"Parse error: {e} on line: {line}")
        return None
    return data

def find_arduino_port():
    import serial.tools.list_ports
    ports = list(serial.tools.list_ports.comports())
    for port in ports:
        if "Arduino" in port.description or "USB Serial" in port.description:
            return port.device
    return None

def load_existing_logs():
    try:
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, 'r') as f:
                logs = json.load(f)
                if len(logs) > 0:
                    leak_predictor.train(logs)
                print(f"Trained model with {len(logs)} historical records")
                return deque(logs[-MAX_LOG_ENTRIES:], maxlen=MAX_LOG_ENTRIES)
    except Exception as e:
        print(f"Error loading logs: {e}")
    return deque(maxlen=MAX_LOG_ENTRIES)

def save_logs():
    try:
        with open(LOG_FILE, 'w') as f:
            logs_list = [
                {k: v for k, v in log.items() if k != '_id'} 
                for log in list(sensor_logs)
            ]
            json.dump(logs_list, f, indent=2)
            print(f"Saved {len(logs_list)} logs to {LOG_FILE}")
    except Exception as e:
        print(f"Error saving logs: {e}")

leak_predictor = LeakPredictor()

def read_serial():
    global latest_data, historical_data
    ensure_log_file()
    try:
        sensor_logs.extend(load_existing_logs())
        print(f"Loaded {len(sensor_logs)} existing logs")
        
        if len(sensor_logs) > 0:
            leak_predictor.train(list(sensor_logs))
        
    except Exception as e:
        print(f"Error loading existing logs: {e}")

    while True:
        try:
            port = find_arduino_port() or 'COM5'
            print(f"Attempting to connect to {port}")
            ser = serial.Serial(port, 115200, timeout=1)

            while True:
                line = ser.readline().decode('utf-8').strip()
                if line:
                    data = parse_serial_data(line)
                    if data:
                        recent_data = list(sensor_logs)[-20:]
                        leak_probability = leak_predictor.predict(recent_data)
                        data['leak_probability'] = f"{leak_probability:.2%}"
                        data['timestamp'] = datetime.now().isoformat()
                        data['_id'] = str(time.time())
                        
                        sensor_logs.append(data)
                        
                        if len(sensor_logs) % 5 == 0:
                            save_logs()
                        
                        latest_data.update(data)

                        try:
                            now = datetime.now().strftime('%H:%M:%S')
                            if now not in historical_data['timestamps']:
                                historical_data['timestamps'].append(now)

                                historical_data['temperature'].append(
                                    float(latest_data['temperature']) if latest_data.get('temperature') != 'N/A' else None
                                )
                                historical_data['pressure'].append(
                                    float(latest_data['pressure']) if latest_data.get('pressure') != 'N/A' else None
                                )
                                historical_data['flow'].append(
                                    float(latest_data['flow']) if latest_data.get('flow') else None
                                )
                                historical_data['water_flow'].append(
                                    float(latest_data.get('water_flow', 0)) if latest_data.get('water_flow') else None
                                )
                                
                                for key in historical_data:
                                    historical_data[key] = historical_data[key][-50:]
                        except Exception as e:
                            print(f"Historical data error: {e}")

        except serial.SerialException as e:
            print(f"Serial port error: {e}. Retrying in 5 seconds...")
            time.sleep(5)
        except Exception as e:
            print(f"Unexpected error: {e}. Retrying in 5 seconds...")
            time.sleep(5)

@app.route('/data')
def get_data():
    return {
        'current': latest_data,
        'historical': historical_data
    }

@app.route('/')
def index():
    return render_template('index.html')

async def websocket_handler(websocket):
    try:
        last_sent = {}
        update_interval = 1.0
        while True:
            current_data = {
                'current': {
                    **latest_data,
                    'timestamp': datetime.now().isoformat(),
                    'water_flow': latest_data.get('flow', '0'),
                    'total_volume': latest_data.get('total_volume', '0'),
                    'leak_probability': latest_data.get('leak_probability', '0%')
                },
                'historical': {
                    **historical_data,
                    'leak_predictions': leak_predictor.prediction_history
                }
            }
            await websocket.send(json.dumps(current_data))
            last_sent = current_data.copy()
            await asyncio.sleep(update_interval)
    except websockets.exceptions.ConnectionClosed:
        pass

@app.route('/logs')
def get_logs():
    return {'logs': list(sensor_logs)}

import atexit
atexit.register(save_logs)

import signal
def signal_handler(signum, frame):
    print("Saving logs before exit...")
    save_logs()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

if _name_ == 'main':
    print(f"Log file location: {LOG_FILE}")
    thread = threading.Thread(target=read_serial, daemon=True)
    thread.start()
    
    async def main():
        ws_server = await websockets.serve(
            websocket_handler,
            "localhost",
            8765,
            ping_interval=None
        )
        
        flask_thread = threading.Thread(
            target=lambda: app.run(host='localhost', port=5000, debug=False),
            daemon=True
        )
        flask_thread.start()
        
        await ws_server.wait_closed()
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Shutting down...")
    except Exception as e:
        print(f"Error: {e}")
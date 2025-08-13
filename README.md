# 📡 ESP32 Sensor Dashboard

A real-time IoT dashboard using **DOIT ESP32 DEVKIT V1**, Python backend, and web-based visualization. The system collects sensor data, processes it using **machine learning**, and displays it on an interactive dashboard.

---

## 📑 Table of Contents

- [Overview](#overview)
- [Hardware Requirements](#hardware-requirements)
- [Software Requirements](#software-requirements)
- [Installation](#installation)

  - [Arduino Setup](#arduino-setup)
  - [Python Backend Setup](#python-backend-setup)

- [Running the Project](#running-the-project)
- [Accessing the Dashboard](#accessing-the-dashboard)
- [Troubleshooting](#troubleshooting)
- [Contributors](#contributors)
- [License](#license)

---

## 📝 Overview

This project integrates **ESP32 microcontroller sensors** with a Python backend and a web dashboard to provide real-time data monitoring and analytics.

**Key Features:**

- Real-time sensor data acquisition
- Data processing using **scikit-learn**
- WebSocket-based live updates
- Flask-based REST API
- Interactive dashboard accessible via browser

---

## 🔌 Hardware Requirements

- **DOIT ESP32 DEVKIT V1**
- Sensors (as per project requirements)
- USB cable for ESP32 connection
- Computer with **Arduino IDE** installed

---

## 💻 Software Requirements

**Arduino Side**

- Arduino IDE (latest version)
- ESP32 board package installed
- All required sensor libraries pre-installed in Arduino IDE

**Python Side**

- Python 3.8+
- Required packages:

  ```bash
  flask
  flask-cors
  websockets
  scikit-learn
  numpy
  ```

---

## ⚙ Installation

### **Arduino Setup**

1. Connect the **ESP32 DEVKIT V1** to your computer (appears as `COM5` on Windows).
2. Open **Arduino IDE**.
3. Go to **Tools**:

   - Board → `DOIT ESP32 DEVKIT V1`
   - Port → `COM5`

4. Open the provided `.ino` Arduino code.
5. Upload the sketch to the ESP32.
6. Open **Serial Monitor** to check readings.
7. Once data appears, **close the Serial Monitor**.

---

### **Python Backend Setup**

1. Clone the repository:

   ```bash
   git clone https://github.com/your-username/esp32-sensor-dashboard.git
   cd esp32-sensor-dashboard
   ```

2. Install dependencies:

   ```bash
   pip install flask flask-cors websockets scikit-learn numpy
   ```

---

## 🚀 Running the Project

1. Ensure Arduino setup is complete and Serial Monitor is closed.
2. In **VS Code** or terminal, navigate to the project folder.
3. Run:

   ```bash
   python server.py
   ```

4. Wait for the backend to initialize.

---

## 🌐 Accessing the Dashboard

- Open your browser and go to:

  ```
  http://localhost:5000/
  ```

- You should now see the **real-time dashboard**.

---

## 🛠 Troubleshooting

- **ESP32 not detected on COM5** → Check USB cable & drivers.
- **Serial Monitor not showing data** → Verify correct baud rate in Arduino code.
- **Dashboard not updating** → Ensure WebSocket connection is open and Python server is running.

## 📜 License

This project is licensed under the [MIT License](LICENSE).

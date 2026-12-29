# ESP32 Predictive Maintenance

## Day 1: sensing, logging and anomaly alerts

An ESP32 reads a thermistor and a speed sensor and publishes the readings over Wi-Fi with MQTT. A Raspberry Pi logs them and flags unusual temperatures.

### Status
- Working: temperature reading, MQTT to the Pi, CSV logging, anomaly alerts on `esp32/alerts`
- Partly done: the speed sensor counts pulses, but there is no disc yet, so no RPM
- Not started: machine learning model and fault prediction

### Hardware
- ESP32 Dev Module
- Thermistor module (AO to GPIO 34)
- Slot-type speed sensor module (DO to GPIO 27)
- Raspberry Pi on the same network, USB cable, jumper wires

Power the modules from 3V3 and GND so their outputs stay within the ESP32's 3.3 V limit.

### Files
- `esp32_sensors/esp32_sensors.ino`: ESP32 sketch
- `logger.py`: saves readings to `~/sensor_log.csv`
- `faultcheck.py`: detects anomalies and publishes alerts
- `DESIGN.md`: how it works

### Setup
#### Raspberry Pi
```bash
sudo apt update
sudo apt install mosquitto mosquitto-clients python3-paho-mqtt
```

If the ESP32 cannot connect, add these lines to `/etc/mosquitto/conf.d/local.conf`, then run `sudo systemctl restart mosquitto`:

```
listener 1883
allow_anonymous true
```

This lets anyone on your network connect. Use it only for a demo on a trusted network.

#### ESP32
1. In Arduino IDE, install the ESP32 board package and the PubSubClient library.
2. In the sketch, set your Wi-Fi name, password and the Pi's IP address. Do not commit the real password.
3. Upload, then open Serial Monitor at 115200 baud. Wi-Fi must be 2.4 GHz.

### Run (on the Pi)
Use a separate terminal for each:

```bash
python3 logger.py
```

```bash
python3 faultcheck.py
```

```bash
mosquitto_sub -h localhost -t esp32/alerts
```

## Day 2: LLM troubleshooting advice

When an alert fires, the Pi sends the alert and the last 30 readings to a laptop running Gemma 3 1B. The model replies with what to check first, and the Pi publishes the advice to `esp32/advice`.

### Status
- Working: alert to advice, fully local, on `esp32/advice`
- Still partly done: speed sensor has no disc yet
- Not started: machine learning model for fault prediction

### How an alert works
1. `faultcheck.py` flags an abnormal temperature and publishes an alert.
2. It sends the alert and the last 30 readings to the laptop, at most once every 2 minutes.
3. `server.py` adds the project details to the prompt and runs Gemma.
4. The Pi prints the advice and publishes it to `esp32/advice`.

### New hardware and files
- A laptop on the same network, to run the model
- `server.py`: runs on the laptop and serves Gemma on port 8000
- `faultcheck.py`: now also requests advice on each alert

### Setup
#### Raspberry Pi
The Pi's system Python blocks pip, so use a virtual environment for the requests library:

```bash
python3 -m venv --system-site-packages ~/faultenv
source ~/faultenv/bin/activate
pip install requests
```

#### Laptop (Windows)
1. Accept the Gemma licence at huggingface.co/google/gemma-3-1b-it and create a Read token.
2. Install the packages and log in:

```bat
pip install torch transformers flask huggingface_hub
hf auth login
```

3. Set your Wi-Fi network to Private, then allow port 8000 in an administrator PowerShell:

```powershell
Set-NetConnectionProfile -NetworkCategory Private
New-NetFirewallRule -DisplayName "LLM server" -Direction Inbound -Protocol TCP -LocalPort 8000 -Profile Private -Action Allow
```

Keep the server on your home network. Do not port-forward it.

#### Shared token
Make up a secret and set the same value on both machines, in the terminal that runs each script. Never commit it.

```bash
python -c "import secrets; print(secrets.token_hex(16))"
```

### Run
On the laptop (Command Prompt), start the server first:

```bat
set LLM_TOKEN=your-secret
python server.py
```

On the Pi, use a separate terminal for each:

```bash
python3 logger.py
```

```bash
source ~/faultenv/bin/activate
export LLM_TOKEN=your-secret
python faultcheck.py
```

```bash
mosquitto_sub -h localhost -t esp32/alerts -t esp32/advice
```

Set `LAPTOP_URL` in `faultcheck.py` to `http://<laptop-ip>:8000/troubleshoot`.

### Issues and fixes
- Connection timed out: set the Wi-Fi network to Private, then check the firewall rule and the laptop IP.
- 401 Unauthorized: set the same `LLM_TOKEN` on both machines and restart both scripts.
- Read timed out: use `max_new_tokens=150`, a 240 second timeout and the 2 minute cooldown.
- Advice names the wrong sensor: tell the prompt that temperature alerts concern the thermistor on GPIO 34 only.

### Next
- Line follower robot with a PID control loop
- A disc for the speed sensor, to get RPM
- A machine learning model for fault prediction
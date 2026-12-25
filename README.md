# ESP32 Predictive Maintenance (Day 1)

An ESP32 reads a thermistor and a speed sensor and publishes the readings over Wi-Fi with MQTT. A Raspberry Pi logs them and flags unusual temperatures.

## Status
- Working: temperature reading, MQTT to the Pi, CSV logging, anomaly alerts on `esp32/alerts`
- Partly done: the speed sensor counts pulses, but there is no disc yet, so no RPM
- Not started: machine learning model and fault prediction

## Hardware
- ESP32 Dev Module
- Thermistor module (AO to GPIO 34)
- Slot-type speed sensor module (DO to GPIO 27)
- Raspberry Pi on the same network, USB cable, jumper wires

Power the modules from 3V3 and GND so their outputs stay within the ESP32's 3.3 V limit.

## Files
- `esp32_sensors/esp32_sensors.ino`: ESP32 sketch
- `logger.py`: saves readings to `~/sensor_log.csv`
- `faultcheck.py`: detects anomalies and publishes alerts
- `DESIGN.md`: how it works

## Setup
### Raspberry Pi
    sudo apt update
    sudo apt install mosquitto mosquitto-clients python3-paho-mqtt

If the ESP32 cannot connect, add these lines to `/etc/mosquitto/conf.d/local.conf`, then run `sudo systemctl restart mosquitto`:

    listener 1883
    allow_anonymous true

This lets anyone on your network connect. Use it only for a demo on a trusted network.

### ESP32
1. In Arduino IDE, install the ESP32 board package and the PubSubClient library.
2. In the sketch, set your Wi-Fi name, password and the Pi's IP address. Do not commit the real password.
3. Upload, then open Serial Monitor at 115200 baud. Wi-Fi must be 2.4 GHz.

## Run (on the Pi)
    python3 logger.py
    python3 faultcheck.py
    mosquitto_sub -h localhost -t esp32/alerts

Use a separate terminal for each.

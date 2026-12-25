# Design

## Goal
Spot abnormal machine behaviour early, as a first step towards predicting faults.

## Data flow
```mermaid
flowchart LR
  T[Thermistor] --> E[ESP32]
  S[Speed sensor] --> E
  E -->|Wi-Fi, esp32/sensors| B[Mosquitto on Pi]
  B --> L[logger.py to CSV]
  B --> F[faultcheck.py]
  F -->|esp32/alerts| B
```

## Message
Sent once a second:

    {"raw":1500,"temp_c":26.7,"pulses":0}

## Temperature calibration
`temp_c = 26.7 + 0.0597 * (1500 - raw)`

The two points are room temperature (raw 1500, 26.7 C) and a pinched bead (raw 1394, assumed about 33 C). It is a rough linear fit, suitable only near room temperature.

## Anomaly detection
- Learns the mean and standard deviation from the first 60 readings (minimum deviation 0.3 C)
- Alerts when a reading is more than 4 deviations from the mean
- Alerts when temperature changes by more than 2 C between readings
- Updates the baseline from the last 300 normal readings

This is a statistical baseline, not a trained model.

## Decisions
- MQTT, so more subscribers can be added without changing the ESP32
- MQTT retries without blocking, so readings still print if the broker is down
- Calibrated from measurements because the assumed 10K values did not match the readings

## Limitations
- A very slow temperature rise can be absorbed into the baseline
- The baseline is lost when the script restarts
- MQTT has no password or encryption

## Next steps
1. Add a notched disc and calculate RPM
2. Calibrate against a real thermometer
3. Collect data and train a model such as Isolation Forest

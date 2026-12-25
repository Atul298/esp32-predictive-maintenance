import csv
import json
import os
import time

import paho.mqtt.client as mqtt

BROKER = "localhost"
PORT = 1883
TOPIC = "esp32/sensors"
CSV_FILE = os.path.expanduser("~/sensor_log.csv")

# Write the header once, if the file is new
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, "w", newline="") as f:
        csv.writer(f).writerow(["time", "raw", "temp_c", "pulses"])


def on_connect(client, userdata, flags, rc, *args):
    print("Connected to broker, rc =", rc)
    client.subscribe(TOPIC)


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
    except ValueError:
        print("Skipping bad message:", msg.payload)
        return
    row = [
        time.strftime("%Y-%m-%d %H:%M:%S"),
        data.get("raw"),
        data.get("temp_c"),
        data.get("pulses"),
    ]
    with open(CSV_FILE, "a", newline="") as f:
        csv.writer(f).writerow(row)
    print(row)


try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
except AttributeError:
    client = mqtt.Client()

client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, PORT)
client.loop_forever()
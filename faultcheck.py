import json
import statistics
import time
from collections import deque

import paho.mqtt.client as mqtt

BROKER = "localhost"
PORT = 1883
TOPIC = "esp32/sensors"
ALERT_TOPIC = "esp32/alerts"

LEARN_COUNT = 60      # readings used to learn normal
Z_LIMIT = 4.0         # how many standard deviations counts as abnormal
JUMP_LIMIT = 2.0      # degrees C change in one second counts as a jump
MIN_STD = 0.3         # floor so a very steady sensor does not over-alert

learn = []
window = deque(maxlen=300)
mean = None
std = None
last_temp = None


def on_connect(client, userdata, flags, rc, *args):
    print("Connected to broker, rc =", rc)
    client.subscribe(TOPIC)
    print("Learning normal from the first", LEARN_COUNT, "readings. Keep the sensor still.")


def alert(client, text):
    stamp = time.strftime("%H:%M:%S")
    print(stamp, "ALERT:", text)
    client.publish(ALERT_TOPIC, text)


def on_message(client, userdata, msg):
    global mean, std, last_temp
    try:
        data = json.loads(msg.payload.decode())
        temp = float(data["temp_c"])
    except (ValueError, KeyError, TypeError):
        return

    # Learning phase
    if mean is None:
        learn.append(temp)
        if len(learn) >= LEARN_COUNT:
            mean = statistics.mean(learn)
            std = max(statistics.pstdev(learn), MIN_STD)
            window.extend(learn)
            print("Learned normal: mean %.1f C, std %.2f" % (mean, std))
        last_temp = temp
        return

    # Check 1: far from normal
    z = (temp - mean) / std
    if abs(z) > Z_LIMIT:
        alert(client, "Temperature %.1f C is %.1f sigma from normal (%.1f C)" % (temp, z, mean))
    else:
        # Only slow-learn from readings that look normal
        window.append(temp)
        mean = statistics.mean(window)
        std = max(statistics.pstdev(window), MIN_STD)

    # Check 2: sudden jump
    if last_temp is not None and abs(temp - last_temp) > JUMP_LIMIT:
        alert(client, "Sudden jump: %.1f C to %.1f C in one second" % (last_temp, temp))
    last_temp = temp

    print("%.1f C  z=%.1f" % (temp, z))


try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
except AttributeError:
    client = mqtt.Client()

client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, PORT)
client.loop_forever()
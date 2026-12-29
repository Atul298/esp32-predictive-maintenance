import os
import torch
from flask import Flask, request, jsonify
from transformers import AutoTokenizer, AutoModelForCausalLM

MODEL_ID = "google/gemma-3-1b-it"
TOKEN = os.environ.get("LLM_TOKEN", "")

SYSTEM_CONTEXT = """You are the troubleshooting assistant for one specific project.
HARDWARE: An ESP32 reads a thermistor (analog, GPIO 34, converted from raw ADC to degrees Celsius)
and a speed sensor (digital pulses on GPIO 27, counted every second).
It publishes JSON to the MQTT topic esp32/sensors every second over Wi-Fi.
A Raspberry Pi runs the Mosquitto broker (192.168.0.16, port 1883), a logger that writes a CSV,
and a fault check that learns normal behaviour and flags faults.
RULES: Only suggest steps that fit this setup. Give 3 to 5 short numbered steps, most likely cause first.
Check the cheap things first: wiring, power, Wi-Fi, broker, then sensor, then code.
If the data is not enough to be sure, say what to measure next. Do not invent parts that are not listed.
Temperature alerts are about the thermistor on GPIO 34 only. Never mention GPIO 27 unless the alert says speed."""

tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
model = AutoModelForCausalLM.from_pretrained(MODEL_ID, torch_dtype=torch.bfloat16)
model.eval()

app = Flask(__name__)


@app.route("/troubleshoot", methods=["POST"])
def troubleshoot():
    if TOKEN and request.headers.get("X-Token") != TOKEN:
        return jsonify(error="unauthorized"), 401
    data = request.get_json(force=True)
    alert = data.get("alert", "unknown alert")
    readings = data.get("readings", [])
    lines = "\n".join(str(r) for r in readings[-30:])
    user_msg = (
        f"{SYSTEM_CONTEXT}\n\nALERT: {alert}\n"
        f"RECENT READINGS (oldest first):\n{lines}\n\n"
        "What is the likely cause, and what should I check, in order?"
    )
    user_msg += " Readings are arriving, so skip Wi-Fi and broker. Give 3 steps, one short sentence each."
    messages = [{"role": "user", "content": [{"type": "text", "text": user_msg}]}]
    inputs = tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, tokenize=True,
        return_dict=True, return_tensors="pt",
    )
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=150, do_sample=False)
    reply = tokenizer.decode(
        out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True
    )
    return jsonify(advice=reply.strip())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
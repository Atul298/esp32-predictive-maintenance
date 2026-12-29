from transformers import pipeline

MODEL = "Qwen/Qwen2.5-0.5B-Instruct"  # try Qwen/Qwen2.5-1.5B-Instruct if answers are weak

GUIDE = """Troubleshooting guide:
- Temperature rising and speed falling: likely blockage or bearing friction. Check the shaft turns freely.
- Temperature rising and speed normal: likely poor cooling or a nearby heat source. Check airflow.
- Speed zero and temperature normal: likely stall, loose coupling, or speed sensor unplugged. Check the sensor wiring first.
- Temperature reading flat and not changing at all: likely thermistor unplugged. Check the thermistor wiring.
- Everything normal: no fault."""

SYSTEM = (
    "You are a motor maintenance assistant. Use only the readings and the guide given. "
    "Reply in exactly two lines. Line 1: 'Cause: ' then the most likely cause. "
    "Line 2: 'Check first: ' then one action."
)

pipe = pipeline("text-generation", model=MODEL, dtype="auto")


def diagnose(temp_start, temp_now, rpm_start, rpm_now):
    evidence = (
        f"Last 60 seconds: temperature {temp_start} C to {temp_now} C, "
        f"speed {rpm_start} RPM to {rpm_now} RPM."
    )
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": GUIDE + "\n\n" + evidence},
    ]
    out = pipe(messages, max_new_tokens=80, do_sample=False)
    return out[0]["generated_text"][-1]["content"]


# (name, temp_start, temp_now, rpm_start, rpm_now, word the answer should contain)
CASES = [
    ("blocked", 27, 36, 1200, 700, "blockage"),
    ("poor cooling", 27, 38, 1200, 1190, "cooling"),
    ("stalled or sensor unplugged", 27, 27, 1200, 0, "sensor"),
    ("thermistor unplugged", 27, 27, 1200, 1200, "thermistor"),
    ("normal", 27, 27, 1200, 1200, "no fault"),
]

correct = 0
for name, t0, t1, r0, r1, keyword in CASES:
    answer = diagnose(t0, t1, r0, r1)
    hit = keyword in answer.lower()
    correct += hit
    print(f"--- {name} ---")
    print(answer)
    print("match:", hit, "\n")

print(f"Score: {correct} of {len(CASES)}")
from transformers import pipeline

pipe = pipeline("text-generation", model="Qwen/Qwen2.5-0.5B-Instruct")

messages = [{"role": "user", "content": "A motor is overheating and slowing down. Give 3 likely causes."}]
out = pipe(messages, max_new_tokens=200)
print(out[0]["generated_text"][-1]["content"])
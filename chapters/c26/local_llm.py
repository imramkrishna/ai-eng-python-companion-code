"""Call a local model served by Ollama and measure its speed."""

import httpx


def ollama_chat(client: httpx.Client, model: str, prompt: str) -> tuple[str, float]:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": 0.2},
    }
    resp = client.post("/api/chat", json=payload, timeout=120.0)
    resp.raise_for_status()
    data = resp.json()
    tokens_per_s = data["eval_count"] / (data["eval_duration"] / 1e9)  # ns -> s
    return data["message"]["content"], tokens_per_s


if __name__ == "__main__":
    with httpx.Client(base_url="http://localhost:11434") as client:
        text, speed = ollama_chat(client, "llama3.2:3b", "Why is PM2.5 harmful?")
    print(text)
    print(f"{speed:.1f} tokens/s")

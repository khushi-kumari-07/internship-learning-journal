import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

MODEL = os.getenv("NOVA_MODEL", "qwen2.5:1.5b")
URL = "http://127.0.0.1:11434/api/chat"


def ask(role, prompt, history=(), schema=None):
    messages = [{"role": "system", "content": role}]
    messages.extend(history)
    messages.append({"role": "user", "content": prompt})

    data = {
        "model": MODEL,
        "stream": False,
        "messages": messages,
        "options": {
            "num_ctx": 200,
            "num_predict": 1024,
            "temperature": 0 if schema else 0.4,
        },
    }

    if schema:
        data["format"] = schema

    req = Request(
        URL,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )

    print("Thinking...")

    try:
        with urlopen(req, timeout=180) as response:
            result = json.load(response)

        message = result.get("message") or {}
        answer = (message.get("content") or "").strip()

        if not answer:
            raise ValueError("Empty reply from Ollama.")

        if result.get("done_reason") == "length":
            print("Warning: reply hit num_predict limit and may be truncated.")

        return answer

    except HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        print(f"Ollama HTTP {err.code}: {body}")

    except OSError as err:
        print(f"Connection error ({err}). Is Ollama running and model pulled?")

    except (ValueError, KeyError, TypeError) as err:
        print(f"Response error: {err}")

    return ""


if __name__ == "__main__":
    system_role = (
        "You are a clear, friendly topic explainer. "
        "Explain concepts simply with one short example."
    )
    print(ask(system_role, "Say hello to the class."))
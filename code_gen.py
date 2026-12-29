"""Standalone realskill_2.0 code generator demo. Requires Python 3 and a local Ollama server."""
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

URL = "http://127.0.0.1:11434/api/chat"
MODEL = "qwen2.5:1.5b"
OPTIONS = {
    "num_ctx": 2048, "num_predict": 256,
    "temperature": 0.2, "top_p": 0.9, "top_k": 40,
}
SYSTEM = (
    "You are realskill_2.0, a coding assistant. Write concise, complete source code. "
    "Default to Python unless another language is requested. "
    "For edits, return the entire revised code. Return code only, without Markdown."
)


def size(text):
    # Conservative approximation for this demo, not a tokenizer.
    return len(text.encode("utf-8"))


def generate_code(task, history):
    """Use one session's recent turns. Update history only after a complete reply."""
    task = task.strip()
    if not task:
        raise ValueError("Enter a coding task.")
    if size(task) > 1000:
        raise ValueError("Shorten your task to 1,000 UTF-8 bytes or fewer.")

    # Leave space for the answer and chat template. Keep complete pairs together.
    budget = OPTIONS["num_ctx"] - OPTIONS["num_predict"] - 128 - size(SYSTEM) - size(task)
    recent = []
    for question, answer in reversed(history):
        cost = size(question) + size(answer) + 24
        if cost > budget:
            break
        recent.insert(0, (question, answer))
        budget -= cost
    if history and not recent:
        raise ValueError("Previous code won't fit. Shorten your request or use /clear to start over.")
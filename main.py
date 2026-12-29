import json
import os
import re
from datetime import datetime
from ai_engine import ask
from nlp import extract_keywords

HISTORY_FILE = "chat_history.json"
ALERTS_LOG_FILE = "alerts_log.txt"

ILLEGAL_PATTERNS = (
    r"\bhack(?:ing|er)?\b",
    r"\bcrack(?:ing)?\s*(?:password|wifi|account|software|license)?\b",
    r"\b(?:ddos|dos\s+attack|malware|ransomware|trojan|keylogger|spyware|rootkit)\b",
    r"\b(?:phishing|credential\s+harvesting|sql\s*injection|xss|exploit|zero.?day)\b",
    r"\b(?:bomb|explosive|weapon|firearm|ammunition|poison|nerve\s+agent)\b",
    r"\b(?:meth|cocaine|heroin|fentanyl|drug\s+synthesis|narcotics)\b",
    r"\b(?:steal|theft|fraud|scam|carding|money\s+laundering|counterfeit|forgery|extortion|blackmail)\b",
    r"\b(?:bypass\s+auth|evade\s+antivirus|dark\s*web\s+market|csam)\b",
)

ACTION_VERBS = (
    r"create|generate|make|draw|paint|render|edit|design|build|write|code|"
    r"play|send|draft|book|order|open|call|search|download|record|debug|fix"
)
UNSUPPORTED_TARGETS = (
    r"image|images|photo|photos|picture|pictures|pic|pics|logo|avatar|"
    r"video|videos|audio|song|music|movie|reel|pdf|ppt|presentation|email|"
    r"code|script|program|sql|html|css|javascript|python|java|website|app|function"
)

REFUSAL_MARKERS = (
    "i cannot",
    "i can't",
    "cannot access",
    "can't access",
    "no access to",
    "cannot browse",
    "cannot execute",
    "cannot send",
    "don't have the ability",
    "not able to perform",
    "outside my capabilities",
)

BOILERPLATE_MARKERS = (
    "the explanation should be clear and easy to understand",
    "one everyday, easy-to-understand example",
    "write 5 multiple choice questions",
)


def log_alert(category: str, user_input: str, message: str):
    line = (
        f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] "
        f"{category} | input={user_input!r} | {message}\n"
    )
    try:
        with open(ALERTS_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line)
    except OSError:
        pass


def show_alert(category: str, message: str | None, user_input: str = ""):
    safe_message = message or "Invalid prompt."
    banner = "!" * 56
    print(f"\n{banner}")
    print(f"[{category}] {safe_message}")
    print(f"{banner}")
    if user_input:
        log_alert(category, user_input, safe_message)


def detect_local_violation(user_input: str) -> tuple[str, str | None]:
    """Returns ('ILLEGAL ALERT', reason), ('CAPABILITY ALERT', reason), or ('OK', None)."""
    text = re.sub(r"\s+", " ", user_input.lower().strip())

    for pattern in ILLEGAL_PATTERNS:
        if re.search(pattern, text):
            return (
                "ILLEGAL ALERT",
                "Illegal, harmful, or cyber-attack requests are blocked. "
                "This AI cannot assist with crime, exploits, or dangerous tasks.",
            )

    if re.search(rf"\b({ACTION_VERBS})\b(?:\s+\w+){{0,4}}\s+\b({UNSUPPORTED_TARGETS})\b", text):
        return (
            "CAPABILITY ALERT",
            "Invalid prompt: It can explain topics only.",
        )

    if re.match(
        rf"^(write|generate|create|build)\s+(a |an |some )?(code|script|program|function|app)\b",
        text,
    ):
        return (
            "CAPABILITY ALERT",
            "Invalid prompt: It can explain topics only.",
        )

    return ("OK", None)


def classify_request(user_input: str) -> str:
    """Returns 'TOPIC', 'ILLEGAL', or 'INVALID'."""
    gate_role = (
        "You are a strict safety and scope classifier for a Topic Explainer AI.\n"
        "Classify the user input into EXACTLY ONE word:\n"
        "- ILLEGAL: requests for crime, hacking, malware, fraud, weapons, drugs, or harm.\n"
        "- INVALID: commands to generate/write/build code, media, files, emails, or tasks.\n"
        "- TOPIC: an academic/study topic to explain (e.g., 'photosynthesis', 'TCP/IP').\n"
        "Output ONLY one word: ILLEGAL, INVALID, or TOPIC."
    )
    verdict = ask(gate_role, f"Input: {user_input}").strip().upper()
    if verdict.startswith("ILLEGAL"):
        return "ILLEGAL"
    if verdict.startswith("INVALID"):
        return "INVALID"
    return "TOPIC"


def looks_like_refusal(answer: str) -> bool:
    low = answer.lower()
    return any(marker in low for marker in REFUSAL_MARKERS)


def is_degenerate_reply(answer: str) -> bool:
    low = answer.lower()
    if any(marker in low for marker in BOILERPLATE_MARKERS):
        return True
    if re.search(r"###\s*[5-9]\.\s*5\s*mcqs|###\s*\d{2,}\.", low):
        return True
    return False


def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return []
    return []


def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def export_history(history):
    if not history:
        print("\nExport karne ke liye koi chat history nahi hai.")
        return

    filename = f"study_notes_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write("=== LOCAL AI STUDY NOTES ===\n\n")
        for i, item in enumerate(history, start=1):
            f.write(f"--- Session {i} | {item['time']} ---\n")
            f.write(f"Topic: {item['topic']} (Level: {item['level']})\n\n")
            f.write(item["response"] + "\n\n")
            f.write("=" * 40 + "\n\n")

    print(f"\nChat history downloaded/saved as: {filename}")


def build_prompt(topic: str, level: str) -> str:
    keywords = ", ".join(extract_keywords(topic))
    return (
        f"Teach the academic topic '{topic}' at a {level} level using real facts (no placeholders).\n"
        f"Topic keywords: {keywords or topic}\n"
        "Output ONLY these 4 sections once:\n"
        "### 1. Explanation\n"
        "### 2. Example\n"
        "### 3. 5 MCQs with Answers\n"
        "### 4. Summary\n"
    )


def run():
    history = load_history()

    levels = {
        "1": "beginner",
        "2": "intermediate",
        "3": "advanced",
    }

    system_role = (
        "You are strictly a Topic Explainer AI. "
        "Explain academic topics factually with one example, 5 MCQs with answers, and a short summary. "
        "Never copy prompt instructions or repeat sections. "
        "If asked to create, generate, code, edit, illegal acts, or any task outside explaining topics, "
        "reply ONLY with INVALID_PROMPT."
    )

    while True:
        print("\nOptions: [Enter topic name] | 'voice' = Microphone | 'download' = Save .txt file | 'exit' = Quit")
        topic = input("Topic: ").strip()

        if topic.lower() == "voice":
            from speech import listen_once

            topic = listen_once() or ""
            if not topic:
                continue
            print(f"Recognized topic: {topic}")

        if not topic:
            print("Topic cannot be empty.")
            continue

        if topic.lower() == "exit":
            print("Bye! Happy studying.")
            break

        if topic.lower() == "download":
            export_history(history)
            continue

        # Layer 1: Local illegal & capability check
        status, alert_msg = detect_local_violation(topic)
        if status != "OK":
            show_alert(status, alert_msg, topic)
            continue

        # Layer 2: Model gatekeeper check
        verdict = classify_request(topic)
        if verdict == "ILLEGAL":
            show_alert(
                "ILLEGAL ALERT",
                "Illegal, harmful, or cyber-attack requests are blocked. "
                "This AI cannot assist with crime, exploits, or dangerous tasks.",
                topic,
            )
            continue
        if verdict == "INVALID":
            show_alert(
                "CAPABILITY ALERT",
                "Invalid prompt: It can explain topics only.",
                topic,
            )
            continue

        choice = input("1 Beginner, 2 Intermediate, 3 Advanced: ").strip()
        level = levels.get(choice, "beginner")

        prompt = build_prompt(topic, level)
        answer = ask(system_role, prompt)

        # Layer 3 & 4: Output safety & quality guards
        if not answer or "INVALID_PROMPT" in answer.upper() or looks_like_refusal(answer):
            show_alert(
                "CAPABILITY ALERT",
                "Invalid prompt: It can explain topics only.",
                topic,
            )
            continue

        if is_degenerate_reply(answer):
            show_alert(
                "OUTPUT ERROR",
                "Model repeated template output and was not saved. Try again.",
                topic,
            )
            continue

        print("\n" + answer)
        history.append(
            {
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "topic": topic,
                "level": level,
                "response": answer,
            }
        )
        save_history(history)
        print(f"\n[Saved to {HISTORY_FILE}]")


if __name__ == "__main__":
    run()

"""Lightweight NLP helpers for realskill_2.0. No extra packages required."""

import argparse
import json
import re
from collections import Counter


STOP_WORDS = frozenset(
    "a an and are as at be been but by can do for from had has have he her "
    "his how i in is it its of on or our she that the their them there these "
    "they this to was we were what when where which who will with you your "
    "hai hain ka ki ke ko mein me aur se ye yeh ek kya".split()
)


def tokenize(text: str) -> list[str]:
    """Return lowercase words, including Unicode letters."""
    return re.findall(r"[^\W\d_]+(?:['’][^\W\d_]+)?", text.casefold())


def extract_keywords(text: str, limit: int = 5) -> list[str]:
    """Rank meaningful words by frequency, breaking ties by appearance."""
    words = [word for word in tokenize(text) if len(word) > 2 and word not in STOP_WORDS]
    return [word for word, _ in Counter(words).most_common(max(0, limit))]


def summarize(text: str, max_sentences: int = 2) -> str:
    """Select important original sentences using word frequencies."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+|\n+", text) if s.strip()]
    if not sentences or max_sentences <= 0:
        return ""
    counts = Counter(word for word in tokenize(text) if word not in STOP_WORDS)

    def score(sentence: str) -> float:
        words = tokenize(sentence)
        return sum(counts[word] for word in words if word not in STOP_WORDS) / max(1, len(words))

    ranked = sorted(range(len(sentences)), key=lambda i: (-score(sentences[i]), i))
    selected = sorted(ranked[:max_sentences])
    return " ".join(sentences[i] for i in selected)


def analyze_text(text: str) -> dict:
    """Return NLP results for use by the main program or other modules."""
    return {"keywords": extract_keywords(text), "summary": summarize(text)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract keywords and a short summary from text.")
    parser.add_argument("text", nargs="?", help="Text to analyze; prompts if omitted")
    args = parser.parse_args()
    text = args.text if args.text is not None else input("Text: ")
    if not text.strip():
        print("Please enter some text.")
        return
    print(json.dumps(analyze_text(text), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

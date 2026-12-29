"""Optional microphone input for the topic explainer."""


def listen_once(language: str = "en-IN") -> str | None:
    """Capture one phrase after consent and transcribe it using Google Speech."""
    try:
        import speech_recognition as sr
    except ImportError:
        print("Speech packages missing. Run using .venv312\\Scripts\\python.exe.")
        return None

    print("Voice input sends the recording to Google for transcription.")
    if input("Continue? (y/n): ").strip().lower() != "y":
        return None

    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            print("Adjusting for background noise...")
            recognizer.adjust_for_ambient_noise(source, duration=0.6)
            print("Speak now...")
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=12)
        return recognizer.recognize_google(audio, language=language).strip() or None
    except sr.WaitTimeoutError:
        print("No speech detected. Try again.")
    except sr.UnknownValueError:
        print("Speech could not be understood. Try again.")
    except sr.RequestError as err:
        print(f"Speech service unavailable: {err}")
    except (OSError, AttributeError) as err:
        print(f"Microphone unavailable: {err}")
    return None


if __name__ == "__main__":
    print(listen_once() or "No text captured.")

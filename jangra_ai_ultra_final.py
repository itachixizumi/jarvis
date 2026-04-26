import json
import os
import queue
import threading
import time
import webbrowser
from datetime import datetime

import psutil
import pyttsx3
import requests
import sounddevice as sd
import tkinter as tk
from vosk import KaldiRecognizer, Model


# ---------------- CONFIG ----------------
WAKE_WORDS = ["izumi", "izumii", "izoomi"]
MODEL_PATH = "models/vosk-small-en-in"
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "mistral"


# ---------------- UI ----------------
class UltraUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("IZUMII AI - UCHIHA MODE")
        self.root.geometry("1200x700")
        self.root.configure(bg="black")

        for i in range(3):
            self.root.grid_rowconfigure(i, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=2)

        self.sys = tk.Label(self.root, fg="red", bg="black", font=("Courier", 12))
        self.sys.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        self.chat = tk.Text(self.root, bg="black", fg="red", font=("Courier", 12))
        self.chat.grid(row=0, column=1, sticky="nsew", padx=8, pady=8)

        self.action = tk.Label(self.root, fg="red", bg="black", font=("Courier", 12))
        self.action.grid(row=1, column=1, sticky="nw", padx=8, pady=8)

        self.voice = tk.Label(
            self.root,
            text="Listening for Izumii...",
            fg="red",
            bg="black",
            font=("Courier", 12),
        )
        self.voice.grid(row=2, column=0, columnspan=2, sticky="ew", padx=8, pady=8)

        self._lock = threading.Lock()
        self._running = True
        self._stats_thread = threading.Thread(target=self.update_stats, daemon=True)
        self._stats_thread.start()

    def log(self, text: str):
        with self._lock:
            self.chat.insert(tk.END, text + "\n")
            self.chat.see(tk.END)

    def update_action(self, text: str):
        self.action.config(text="⚡ " + text)

    def update_voice(self, text: str):
        self.voice.config(text=text)

    def update_stats(self):
        while self._running:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            now = datetime.now().strftime("%H:%M:%S")
            self.sys.config(text=f"CPU: {cpu}%\nRAM: {ram}%\nTIME: {now}")
            time.sleep(1)

    def run(self):
        self.root.mainloop()


ui = UltraUI()


# ---------------- SPEAK ----------------
engine = pyttsx3.init()


def speak(text: str):
    ui.log("AI: " + text)
    engine.say(text)
    engine.runAndWait()


# ---------------- GREETING ----------------
def greet():
    hour = datetime.now().hour
    if 5 <= hour < 12:
        speak("Good morning bhai 😎")
    elif 12 <= hour < 17:
        speak("Good afternoon bhai")
    elif 17 <= hour < 21:
        speak("Good evening bhai")
    else:
        speak("Late ho gaya bhai 😴")


# ---------------- AI ----------------
def ask_ai(prompt: str) -> str:
    try:
        res = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=60,
        )
        res.raise_for_status()
        data = res.json()
        return data.get("response", "Koi response nahi aaya.")
    except Exception:
        return "AI error bhai"


# ---------------- ACTIONS ----------------
def execute(cmd: str):
    if "youtube" in cmd:
        webbrowser.open("https://youtube.com")
        return "YouTube khol diya 😎"

    if "google" in cmd:
        webbrowser.open("https://google.com")
        return "Google open"

    if "whatsapp" in cmd:
        webbrowser.open("https://web.whatsapp.com")
        return "WhatsApp khol diya"

    if "chrome" in cmd:
        os.system("start chrome")
        return "Chrome open"

    if "shutdown" in cmd:
        speak("System band ho raha hai")
        os.system("shutdown /s /t 1")
        return "Shutting down"

    return None


# ---------------- AUDIO ----------------
audio_queue = queue.Queue()


def callback(indata, frames, time_info, status):
    del frames, time_info, status
    audio_queue.put(bytes(indata))


def listen():
    model = Model(MODEL_PATH)
    rec = KaldiRecognizer(model, 16000)

    with sd.RawInputStream(
        samplerate=16000,
        blocksize=8000,
        dtype="int16",
        channels=1,
        callback=callback,
    ):
        ui.log("🎧 Listening...")

        while True:
            data = audio_queue.get()
            if rec.AcceptWaveform(data):
                text = json.loads(rec.Result()).get("text", "")
                if text:
                    yield text.lower()


# ---------------- MAIN ----------------
def main():
    greet()

    for speech in listen():
        ui.log("You: " + speech)

        triggered = False
        command = ""

        for word in WAKE_WORDS:
            if word in speech:
                command = speech.replace(word, "").strip()
                triggered = True
                break

        if not triggered:
            continue

        ui.update_voice("Activated ⚡")

        if not command:
            speak("Haan bhai bol 😎")
            ui.update_voice("Listening for Izumii...")
            continue

        ui.update_action(command)
        action = execute(command)

        reply = ask_ai(f"Reply in Hinglish: {command}")
        speak(action if action else reply)

        ui.update_voice("Listening for Izumii...")


# ---------------- RUN ----------------
if __name__ == "__main__":
    threading.Thread(target=main, daemon=True).start()
    ui.run()

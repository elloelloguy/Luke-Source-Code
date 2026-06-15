import sys
import threading
import subprocess
import os
import json
import datetime
import ollama
import re
import time
import speech_recognition as sr
import pyttsx3
from pystray import Icon, Menu, MenuItem
from PIL import Image
from pycaw.pycaw import AudioUtilities



# ---------------- SPEECH (FIXED + STABLE) ----------------
def speak(text):
    def run():
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 185)

            engine.say(text)
            engine.runAndWait()
            engine.stop()
        except Exception:
            pass

    threading.Thread(target=run, daemon=True).start()


def stop_speaking():
    try:
        engine = pyttsx3.init()
        engine.stop()
    except:
        pass


# ---------------- VOLUME ----------------
def set_volume(percent):
    devices = AudioUtilities.GetSpeakers()
    volume = devices.EndpointVolume

    percent = max(0, min(100, int(percent)))

    volume.SetMute(0, None)
    volume.SetMasterVolumeLevelScalar(percent / 100, None)


# ---------------- AI ----------------
def ask_ai(command):
    response = ollama.chat(
        model="qwen2.5:3b",
        keep_alive="10m",
        messages=[{
            "role": "user",
            "content": f"""
You are a Windows assistant.

Return ONLY JSON objects.

Supported actions:
open_app, search, time, date, set_volume, mute, unmute, lock_screen, logout, open_folder

Examples:
{{"action":"open_app","app":"chrome"}}
{{"action":"search","query":"youtube"}}
{{"action":"set_volume","value":50}}

Command:
{command}
"""
        }]
    )

    return response["message"]["content"]


# ---------------- APP CONTROL ----------------
def open_app(name):
    try:
        subprocess.Popen(f"start {name}", shell=True)
        speak(f"Opening {name}")
        return True
    except Exception:
        return False


# ---------------- AI PROCESSOR ----------------
def process_ai(command):
    stop_speaking()

    result = ask_ai(command)

    json_objects = re.findall(r'\{.*?\}', result)

    if not json_objects:
        speak("I didn't understand that")
        return

    for obj in json_objects:
        try:
            data = json.loads(obj)
        except:
            continue

        action = data.get("action")

        if action == "open_app":
            open_app(data.get("app", ""))

        elif action == "search":
            query = data.get("query", "")
            time.sleep(0.8)

            speak(f"Searching {query}")

            subprocess.Popen(
                f'start chrome "https://www.google.com/search?q={query}"',
                shell=True
            )

        elif action == "time":
            speak(datetime.datetime.now().strftime("%H:%M"))

        elif action == "date":
            speak(datetime.datetime.now().strftime("%d %B %Y"))

        elif action == "lock_screen":
            speak("Locking screen")
            os.system("rundll32.exe user32.dll,LockWorkStation")

        elif action == "logout":
            speak("Logging out")
            os.system("shutdown /l")

        elif action == "set_volume":
            value = data.get("value", 50)
            set_volume(value)
            speak(f"Volume set to {value} percent")

        elif action == "mute":
            AudioUtilities.GetSpeakers().EndpointVolume.SetMute(1, None)
            speak("Muted")

        elif action == "unmute":
            AudioUtilities.GetSpeakers().EndpointVolume.SetMute(0, None)
            speak("Unmuted")

        elif action == "open_folder":
            if data.get("path") == "downloads":
                os.startfile(os.path.expanduser("~/Downloads"))
                speak("Opening downloads")

    speak("Done")


# ---------------- VOICE LISTENER ----------------
def listen_for_hotword():
    recognizer = sr.Recognizer()

    try:
        mic = sr.Microphone()
    except:
        return

    with mic as source:
        recognizer.adjust_for_ambient_noise(source)

    while True:
        try:
            with mic as source:
                audio = recognizer.listen(source, phrase_time_limit=3)

            text = recognizer.recognize_google(audio).lower()

            if "hey luke" in text:
                speak("Yes?")

                try:
                    with mic as source:
                        audio = recognizer.listen(source, timeout=5, phrase_time_limit=6)

                    command = recognizer.recognize_google(audio)

                    threading.Thread(
                        target=process_ai,
                        args=(command,),
                        daemon=True
                    ).start()

                except Exception:
                    speak("I didn't hear that")

        except Exception:
            pass

# ---------------- RESOURCE PATH ----------------
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

# ---------------- TRAY ICON ----------------
tray_icon = None

def quit_luke(icon, item):
    icon.stop()
    os._exit(0)

def create_tray():
    global tray_icon

    try:
        image = Image.open(resource_path("Luke.png"))
    except Exception as e:
        print("Tray icon error:", e)
        return

    tray_icon = Icon(
        "Luke",
        image,
        "Luke Assistant",
        menu=Menu(
            MenuItem("Exit Luke", quit_luke)
        )
    )

    tray_icon.run()

# ---------------- START ----------------
def main():
    threading.Thread(
        target=listen_for_hotword,
        daemon=True
    ).start()

    # pystray runs best on the main thread
    create_tray()


if __name__ == "__main__":
    main()
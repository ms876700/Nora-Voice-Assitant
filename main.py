import webbrowser
import speech_recognition as sr
import pyttsx3
import musicLibrary
import requests
from openai import OpenAI
from gtts import gTTS
import os
import sounddevice as sd
import numpy as np
import scipy.io.wavfile as wav
import tempfile
import subprocess
from dotenv import load_dotenv


# Initialize recognizer and TTS engine
recognizer = sr.Recognizer()
engine = pyttsx3.init()
load_dotenv()

openai_key = os.getenv("OPENAI_API_KEY")
newsapi = os.getenv("NEWS_API_KEY")
# 🔊 TEXT TO SPEECH FUNCTION
def speak(text):
    """
    Converts text to speech using gTTS and plays it using Mac's afplay.
    """
    tts = gTTS(text)
    tts.save("temp.mp3")

    # Play audio safely using subprocess
    subprocess.run(["afplay", "temp.mp3"])

    # Remove temp file after playing
    os.remove("temp.mp3")


# 🎙️ AUDIO RECORDING FUNCTION (NO PYAUDIO)
def record_audio(duration=3, fs=16000):
    """
    Records audio using sounddevice and saves it as a WAV file.
    Returns the file path.
    """
    print("Listening...")

    # Record audio
    recording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='int16')
    sd.wait()

    # Ensure correct shape for WAV
    recording = recording.reshape(-1, 1)

    # Save to temporary file
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    wav.write(temp_file.name, fs, recording)

    return temp_file.name


# 🤖 AI RESPONSE FUNCTION (OPENAI)
def aiProcess(command):
    """
    Sends user command to OpenAI and returns response.
    """
    client = OpenAI(api_key=openai_key)

    completion = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are Nora, a helpful assistant. Give short responses."},
            {"role": "user", "content": command}
        ]
    )

    return completion.choices[0].message.content


# ⚙️ COMMAND HANDLER
def processCommand(c):
    """
    Handles different voice commands.
    """
    c = c.lower()
    print("Processing command:", c)  # Debug line

    # 🌐 Open websites
    if "open google" in c:
        webbrowser.open("https://google.com")
        speak("Opening Google")

    elif "open facebook" in c:
        webbrowser.open("https://facebook.com")
        speak("Opening Facebook")

    elif "open youtube" in c:
        webbrowser.open("https://youtube.com")
        speak("Opening YouTube")

    elif "open linkedin" in c:
        webbrowser.open("https://linkedin.com")
        speak("Opening LinkedIn")

    # 🎵 Play music from custom library
    elif c.startswith("play"):
        try:
            song = c.split(" ")[1]
            link = musicLibrary.music[song]
            webbrowser.open(link)
            speak(f"Playing {song}")
        except:
            speak("Song not found")

    # 📰 NEWS API
    elif any(word in c for word in ["news", "headline", "headlines"]):
        try:
            url = f"https://newsapi.org/v2/top-headlines?country=in&apiKey={newsapi}"
            r = requests.get(url)
            data = r.json()

            # Handle API errors
            if r.status_code != 200:
                print("News API Error:", data)
                speak("Unable to fetch news")
                return

            articles = data.get('articles', [])

            if not articles:
                speak("No news available")
                return

            speak("Here are top headlines")

            # Read top 5 headlines
            for article in articles[:5]:
                print(article['title'])
                speak(article['title'])

        except Exception as e:
            print("News Error:", e)
            speak("Error fetching news")

    # 🤖 AI fallback (chat response)
    else:
        output = aiProcess(c)
        speak(output)


# 🎯 MAIN LOOP
if __name__ == "__main__":
    speak("Initializing Nora")

    active = False  # Controls assistant active mode

    while True:
        try:
            # 🎙️ Record user voice
            audio_file = record_audio()

            # Convert audio to text
            with sr.AudioFile(audio_file) as source:
                audio = recognizer.record(source)

            text = recognizer.recognize_google(audio, language="en-IN").lower()
            print("Heard:", text)

            # 🔥 Wake word detection
            if "nora" in text:
                speak("Yes")
                active = True
                continue

            # 🔥 If assistant is active, process commands
            if active:
                if "stop" in text or "exit" in text:
                    speak("Going to sleep")
                    active = False
                else:
                    processCommand(text)

        except sr.UnknownValueError:
            print("Could not understand")
            speak("Sorry, I didn't catch that")

        except sr.RequestError as e:
            print("API error:", e)
            speak("Network error")

        except Exception as e:
            print("Error:", e)
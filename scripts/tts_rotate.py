"""Gemini TTS, one WAV per line, rotating through several API keys when a daily quota runs out.
Keys are read from the environment variables named in config.json (gemini_key_env). Keys are never printed.

usage: python tts_rotate.py <lines.json> <out_dir> [ids ...] [--voice Puck] [--model ...]
lines.json: {"L01": "첫 줄 대사", "L02": "..."}   (write numbers in words for natural reading)
"""
import argparse, json, os, sys, time, wave
from google import genai
from google.genai import types
from common import config

cfg = config()
ap = argparse.ArgumentParser()
ap.add_argument("lines"); ap.add_argument("out"); ap.add_argument("ids", nargs="*")
ap.add_argument("--voice", default=cfg.get("tts_voice", "Puck"))
ap.add_argument("--model", default=cfg.get("tts_model", "gemini-3.8-flash-tts"))
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)


def key(name):
    v = os.environ.get(name)
    if v or sys.platform != "win32":
        return v
    try:  # Windows: user variables set after this shell started
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


clients = [genai.Client(api_key=k, http_options=types.HttpOptions(api_version="v1beta"))
           for k in (key(n) for n in cfg.get("gemini_key_env", ["GEMINI_API_KEY"])) if k]
if not clients:
    raise SystemExit("no Gemini API key found in the environment variables named in config.json")
ki = 0


def say(text):
    global ki
    tries = 0
    while ki < len(clients) and tries < 6:
        try:
            r = clients[ki].models.generate_content(model=a.model, contents=text, config=types.GenerateContentConfig(
                response_modalities=["AUDIO"], speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=a.voice)))))
            return r.candidates[0].content.parts[0].inline_data.data
        except Exception as e:
            msg = str(e)
            if "PerDay" in msg:
                print(f"key {ki + 1}: daily quota used up, switching", flush=True); ki += 1; continue
            tries += 1; print("retry", msg[:60], flush=True); time.sleep(20 + 10 * tries)
    return None


lines = json.load(open(a.lines, encoding="utf-8-sig"))
for k in (a.ids or lines):
    pcm = say(lines[k])
    if pcm is None:
        print("FAILED", k, flush=True); continue
    with wave.open(os.path.join(a.out, k + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    print(k, f"key{ki + 1}", round(len(pcm) / 48000, 2), "s", flush=True)
    time.sleep(8)

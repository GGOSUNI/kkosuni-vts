import subprocess
import sys
import threading
import json
import time
import psutil
import pyaudio
import numpy as np
import customtkinter as ctk
import keyring
import io
import wave
import base64
import os
import uuid
import shutil
import random
from PIL import Image
import mss
from openai import OpenAI

# [필수 패키지 설치]
def install_requirements():
    packages = {"customtkinter": "customtkinter", "pyaudio": "pyaudio", "psutil": "psutil", 
                "numpy": "numpy", "openai": "openai", "keyring": "keyring", "Pillow": "PIL", 
                "mss": "mss", "pygame": "pygame", "google-cloud-texttospeech": "google.cloud.texttospeech"}
    for pkg, mod in packages.items():
        try: __import__(mod)
        except: subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])

install_requirements()
import pygame
from google.cloud import texttospeech

CONFIG_FILE = "kkosuni_v16_config.json"
APP_NAME = "KkosuniVTS_Secure"
TEMP_DIR = "temp_usage_logs"
LANGUAGES = ["한국어", "English", "日本語", "中文"]

if os.path.exists(TEMP_DIR):
    try: shutil.rmtree(TEMP_DIR, ignore_errors=True)
    except: pass
os.makedirs(TEMP_DIR, exist_ok=True)

class KkosuniVTS(ctk.CTk):
    def __init__(self):
        super().__init__()
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.mixer.init()
        self.p = pyaudio.PyAudio()
        self.config = self.internal_load_config()
        self.is_running = False
        self.in_vol = 0
        self.audio_frames = []
        self.is_processing = False 
        self.stats = {"stt_sec": 0.0, "tts_chars": 0}

        self.title("꼬순이 v16.6 - [Interpolation Restored]")
        self.geometry("1000x950")
        ctk.set_appearance_mode("dark")
        
        self.create_widgets()
        threading.Thread(target=self.resource_loop, daemon=True).start()
        threading.Thread(target=self.vu_loop, daemon=True).start()

    # [중요: 피치 및 속도 보간 로직]
    def apply_interpolation(self, data, pitch_lv, speed_pct):
        # 1. 속도 조절 보간
        rate = speed_pct / 100.0
        if rate != 1.0:
            indices = np.arange(0, len(data), rate)
            data = np.interp(indices, np.arange(len(data)), data).astype(np.int16)
        
        # 2. 피치 조절 보간 (음높이)
        if pitch_lv != 0:
            shift = 1.0 + (pitch_lv * 0.05) # Lv당 5%씩 변동
            indices = np.arange(0, len(data), shift)
            data = np.interp(indices, np.arange(len(data)), data).astype(np.int16)
        return data

    def force_stop_audio(self):
        try:
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
        except: pass

    def internal_load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f: return json.load(f)
            except: pass
        return {}

    def save_config(self):
        try:
            config = {
                "mic": self.combos["mic"].get(), "spk": self.combos["spk"].get(),
                "model": self.combos["model"].get(), "voice": self.combos["voice"].get(),
                "lang": self.combos["lang"].get(), "sens": self.sens_knob.get(),
                "volume": self.sliders["volume"].get(), "pitch": self.sliders["pitch"].get(),
                "speed": self.sliders["speed"].get(), "ignore_self": self.sliders["ignore_self"].get(),
                "talk_freq": self.sliders["talk_freq"].get(),
                "persona": self.persona_text.get("1.0", "end-1c"),
                "wake": self.wake_word.get(), "aliases": self.alias_words.get(), "vision_wake": self.vision_word.get()
            }
            with open(CONFIG_FILE, "w", encoding="utf-8") as f: json.dump(config, f, indent=4, ensure_ascii=False)
        except: pass

    def create_widgets(self):
        self.info_frame = ctk.CTkFrame(self, fg_color="#1E1E1E")
        self.info_frame.pack(fill="x", padx=10, pady=5)
        self.cpu_label = ctk.CTkLabel(self.info_frame, text="CPU: 0%")
        self.cpu_label.pack(side="left", padx=20)
        self.usage_label = ctk.CTkLabel(self.info_frame, text="STT: 0s | TTS: 0c", text_color="#AEEA00")
        self.usage_label.pack(side="right", padx=20)

        m_frame = ctk.CTkFrame(self, fg_color="#2B2B2B")
        m_frame.pack(fill="x", padx=10, pady=5)
        mics, spks = self.get_audio_devices()
        setup = [("🎤 마이크", "mic", mics, 0, 0), ("🔊 스피커", "spk", spks, 0, 2),
                 ("🧠 모델", "model", ["gemini-2.0-flash", "gpt-4o", "gpt-4o-mini"], 1, 0),
                 ("🗣️ 보이스", "voice", ["nova (OpenAI)", "shimmer (OpenAI)", "ko-KR-Standard-A (Google)"], 1, 2),
                 ("🌐 언어", "lang", LANGUAGES, 0, 4)]
        self.combos = {}
        for txt, key, vals, r, c in setup:
            ctk.CTkLabel(m_frame, text=txt).grid(row=r, column=c, padx=10, pady=10)
            cb = ctk.CTkComboBox(m_frame, values=vals, width=180)
            cb.grid(row=r, column=c+1, padx=5); cb.set(self.config.get(key, vals[0] if vals else ""))
            self.combos[key] = cb

        ctk.CTkLabel(m_frame, text="🎚️ 감도").grid(row=1, column=4, padx=5)
        self.sens_knob = ctk.CTkSlider(m_frame, from_=100, to=3000, width=120)
        self.sens_knob.grid(row=1, column=5); self.sens_knob.set(self.config.get("sens", 1000))

        self.slider_panel = ctk.CTkFrame(self, fg_color="#232323")
        self.slider_panel.pack(fill="x", padx=10, pady=5)
        self.val_labels, self.sliders = {}, {}
        s_data = [("Volume", "volume", 0, 100, 80, "%"), ("Pitch", "pitch", -10, 10, 5, "Lv"),
                  ("Speed", "speed", 50, 150, 100, "%"), ("Self Filter", "ignore_self", 0, 100, 40, "%"),
                  ("Talk Freq", "talk_freq", 0, 100, 100, "%")]
        for i, (lab, key, start, end, dval, unit) in enumerate(s_data):
            f = ctk.CTkFrame(self.slider_panel, fg_color="transparent"); f.grid(row=0, column=i, padx=20, pady=10)
            ctk.CTkLabel(f, text=lab, font=("Arial", 10, "bold")).pack()
            cv = self.config.get(key, dval)
            v_lab = ctk.CTkLabel(f, text=f"{cv}{unit}", text_color="#00E5FF"); v_lab.pack()
            self.val_labels[key] = (v_lab, unit)
            s = ctk.CTkSlider(f, from_=start, to=end, width=140, command=lambda v, k=key: self.update_slider_val(k, v))
            s.set(cv); s.pack(); self.sliders[key] = s

        self.tab = ctk.CTkTabview(self, height=250); self.tab.pack(fill="x", padx=10, pady=5)
        t1, t2, t3 = self.tab.add("페르소나"), self.tab.add("호출 설정"), self.tab.add("API 입력")
        self.persona_text = ctk.CTkTextbox(t1, height=180); self.persona_text.pack(fill="both", expand=True)
        self.persona_text.insert("0.0", self.config.get("persona", "다정한 AI 꼬순이야!"))
        self.wake_word = self.create_entry(t2, "메인 호출어", self.config.get("wake", "꼬순아"), 0)
        self.alias_words = self.create_entry(t2, "유사 호칭", self.config.get("aliases", "고순아, 보순아"), 1)
        self.vision_word = self.create_entry(t2, "비전 호출어", self.config.get("vision_wake", "화면 봐"), 2)

        self.api_keys = {}
        for i, p in enumerate(["OpenAI", "Google"]):
            ctk.CTkLabel(t3, text=f"{p} API 키").grid(row=i, column=0, padx=10, pady=10)
            e = ctk.CTkEntry(t3, width=400, show="*"); e.grid(row=i, column=1)
            e.insert(0, keyring.get_password(APP_NAME, p) or ""); self.api_keys[p] = e

        ctrl = ctk.CTkFrame(self, fg_color="#1A1A1A")
        ctrl.pack(fill="x", padx=10, pady=5)
        mon_list = [f"[{i}] {m['width']}x{m['height']}" for i, m in enumerate(mss.mss().monitors[1:], 1)]
        self.display_sel = ctk.CTkComboBox(ctrl, values=mon_list, width=150)
        self.display_sel.pack(side="left", padx=10); self.display_sel.set(mon_list[0] if mon_list else "")
        self.in_vu = ctk.CTkProgressBar(ctrl, width=200, height=15, progress_color="#00E676")
        self.in_vu.pack(side="left", padx=20); self.in_vu.set(0)
        
        self.main_btn = ctk.CTkButton(ctrl, text="시스템 가동", command=self.toggle, width=120, fg_color="#AD1457")
        self.main_btn.pack(side="right", padx=5)
        ctk.CTkButton(ctrl, text="🛑 그만해!", command=self.force_stop_audio, width=80, fg_color="#C62828").pack(side="right", padx=5)
        ctk.CTkButton(ctrl, text="📺 화면 봐!", command=self.manual_vision, width=90, fg_color="#1B5E20").pack(side="right", padx=5)

        self.log_box = ctk.CTkTextbox(self); self.log_box.pack(fill="both", padx=10, pady=5, expand=True)

    def create_entry(self, parent, label, dval, row):
        ctk.CTkLabel(parent, text=label).grid(row=row, column=0, padx=10, pady=5)
        e = ctk.CTkEntry(parent, width=350); e.grid(row=row, column=1); e.insert(0, dval); return e

    def update_slider_val(self, k, v): self.val_labels[k][0].configure(text=f"{int(v)}{self.val_labels[k][1]}")

    def speak(self, text):
        self.force_stop_audio()
        raw_choice = self.combos["voice"].get(); voice_id = raw_choice.split(" ")[0]
        filename = os.path.join(TEMP_DIR, f"v_{uuid.uuid4().hex[:8]}.wav")
        try:
            client = OpenAI(api_key=self.api_keys["OpenAI"].get())
            res = client.audio.speech.create(model="tts-1", voice=voice_id, input=text, response_format="wav")
            # 보간법 적용 프로세스
            with io.BytesIO(res.content) as bio, wave.open(bio, "rb") as wf:
                p = wf.getparams(); raw = np.frombuffer(wf.readframes(p.nframes), dtype=np.int16)
            
            processed = self.apply_interpolation(raw, self.sliders["pitch"].get(), self.sliders["speed"].get())
            
            with wave.open(filename, "wb") as wf:
                wf.setnchannels(p.nchannels); wf.setsampwidth(p.sampwidth); wf.setframerate(p.framerate); wf.writeframes(processed.tobytes())
            
            self.stats["tts_chars"] += len(text)
            pygame.mixer.music.load(filename); pygame.mixer.music.set_volume(self.sliders["volume"].get()/100.0)
            pygame.mixer.music.play()
        except: pass

    def run_llm_response(self, text):
        if random.random() * 100 > self.sliders["talk_freq"].get(): return
        model = self.combos["model"].get(); is_gemini = "gemini" in model
        llm = OpenAI(api_key=self.api_keys["Google" if is_gemini else "OpenAI"].get(),
                     base_url="https://generativelanguage.googleapis.com/v1beta/openai/" if is_gemini else None)
        res = llm.chat.completions.create(model=f"models/{model}" if is_gemini else model,
                                         messages=[{"role":"system","content":self.persona_text.get('1.0','end')},{"role":"user","content":text}])
        ans = res.choices[0].message.content
        self.log_box.insert("end", f"💖 꼬순이: {ans}\n"); self.log_box.see("end"); self.speak(ans)

    def process_audio(self, audio_bytes):
        if self.is_processing: return
        self.is_processing = True
        try:
            if pygame.mixer.music.get_busy():
                if self.in_vol < self.sens_knob.get() * (1 + self.sliders["ignore_self"].get() / 50.0): return
            client = OpenAI(api_key=self.api_keys["OpenAI"].get())
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf: wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(16000); wf.writeframes(audio_bytes)
            buf.seek(0); buf.name = "v.wav"
            text = client.audio.transcriptions.create(model="whisper-1", file=buf).text
            if not text.strip(): return
            self.log_box.insert("end", f"📝 나: {text}\n")
            if self.vision_word.get() in text: self.process_vision(text); return
            wakes = [self.wake_word.get().strip()] + [a.strip() for a in self.alias_words.get().split(",")]
            if any(w in text for w in wakes): self.run_llm_response(text)
        finally: self.is_processing = False

    def process_vision(self, prompt):
        self.force_stop_audio(); self.log_box.insert("end", "👁️ 화면 분석 중...\n")
        try:
            mon_idx = int(self.display_sel.get().split("]")[0].split("[")[-1])
            with mss.mss() as sct:
                img = Image.frombytes("RGB", sct.grab(sct.monitors[mon_idx]).size, sct.grab(sct.monitors[mon_idx]).bgra, "raw", "BGRX")
            buf = io.BytesIO(); img.thumbnail((1280, 720)); img.save(buf, format="JPEG")
            b64 = base64.b64encode(buf.getvalue()).decode()
            model = self.combos["model"].get(); is_gemini = "gemini" in model
            llm = OpenAI(api_key=self.api_keys["Google" if is_gemini else "OpenAI"].get(),
                         base_url="https://generativelanguage.googleapis.com/v1beta/openai/" if is_gemini else None)
            res = llm.chat.completions.create(model=f"models/{model}" if is_gemini else model,
                messages=[{"role":"user","content":[{"type":"text","text":prompt},{"type":"image_url","image_url":{"url":f"data:image/jpeg;base64,{b64}"}}]}])
            ans = res.choices[0].message.content
            self.log_box.insert("end", f"💖 꼬순이(비전): {ans}\n"); self.speak(ans)
        except Exception as e: self.log_box.insert("end", f"⚠️ 비전 에러: {e}\n")

    def toggle(self):
        self.is_running = not self.is_running
        self.main_btn.configure(text="중지" if self.is_running else "시스템 가동", fg_color="#C62828" if self.is_running else "#AD1457")
        if self.is_running:
            self.save_config(); [keyring.set_password(APP_NAME, k, e.get()) for k, e in self.api_keys.items()]
            threading.Thread(target=self.main_audio_engine, daemon=True).start()

    def main_audio_engine(self):
        try:
            stream = self.p.open(format=pyaudio.paInt16, channels=1, rate=16000, input=True, input_device_index=int(self.combos["mic"].get().split(":")[0]), frames_per_buffer=1024)
            is_speak = False; sc = 0
            while self.is_running:
                data = stream.read(1024, exception_on_overflow=False)
                self.in_vol = np.abs(np.frombuffer(data, dtype=np.int16)).mean()
                if self.in_vol > self.sens_knob.get():
                    if not is_speak: is_speak = True; self.audio_frames = []
                    self.audio_frames.append(data); sc = 0
                elif is_speak:
                    sc += 1
                    if sc > 20: is_speak = False; threading.Thread(target=self.process_audio, args=(b"".join(self.audio_frames),), daemon=True).start()
            stream.stop_stream(); stream.close()
        except: self.is_running = False

    def manual_vision(self): threading.Thread(target=self.process_vision, args=("화면 분석해줘",), daemon=True).start()
    def get_audio_devices(self):
        m, s = [], []
        for i in range(self.p.get_device_count()):
            d = self.p.get_device_info_by_index(i)
            if d['maxInputChannels'] > 0: m.append(f"{i}: {d['name']}")
            if d['maxOutputChannels'] > 0: s.append(f"{i}: {d['name']}")
        return m, s
    def resource_loop(self):
        while True:
            try: self.cpu_label.configure(text=f"CPU: {psutil.cpu_percent()}%"); self.usage_label.configure(text=f"STT: {self.stats['stt_sec']:.1f}s | TTS: {self.stats['tts_chars']}c")
            except: break
            time.sleep(2)
    def vu_loop(self):
        while True: self.after(0, lambda: self.in_vu.set(min(self.in_vol/5000, 1.0))); self.in_vol *= 0.6; time.sleep(0.05)

if __name__ == "__main__":
    app = KkosuniVTS()
    app.protocol("WM_DELETE_WINDOW", lambda: (app.save_config(), pygame.mixer.quit(), app.destroy()))
    app.mainloop()
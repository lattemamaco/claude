"""Transcribe an edited audio file as a whole so clipped words show up. Usage: verify_audio.py in.wav"""
import sys, subprocess, numpy as np
from faster_whisper import WhisperModel
a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",sys.argv[1],"-f","s16le","-ac","1","-ar","16000","-"],capture_output=True).stdout,dtype=np.int16).astype(np.float32)/32768
m=WhisperModel("small.en",device="cpu",compute_type="int8")
segs,_=m.transcribe(a,language="en",beam_size=5,condition_on_previous_text=False)
for s in segs: print(f"[{s.start:6.1f}] {s.text.strip()}")

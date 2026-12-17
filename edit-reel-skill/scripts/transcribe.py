"""Word-level transcript with accurate timings.
Splits the audio into speech islands (separated by >=0.3s of silence) and transcribes each island on its own,
so word times cannot drift across long pauses. Usage: transcribe.py audio.wav outprefix"""
import sys, json, subprocess, numpy as np
from faster_whisper import WhisperModel
wav, out = sys.argv[1], sys.argv[2]
SR=16000; HOP=160; SIL_DB=-60; MIN_GAP=0.30; PAD=0.25
a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",wav,"-f","s16le","-ac","1","-ar",str(SR),"-"],capture_output=True).stdout,dtype=np.int16).astype(np.float32)/32768
n=len(a)//HOP
db=20*np.log10(np.sqrt((a[:n*HOP].reshape(n,HOP)**2).mean(1)+1e-12))
loud=db>SIL_DB
isl=[];i=0
while i<n:
    if loud[i]:
        j=i
        while j<n:
            k=j
            while k<n and not loud[k]: k+=1
            if k>=n or (k-j)*HOP/SR>=MIN_GAP: break
            j=k+1 if k<n else n
            while j<n and loud[j]: j+=1
        isl.append([i*HOP/SR,min(j,n)*HOP/SR]); i=j
    else: i+=1
isl=[x for x in isl if x[1]-x[0]>0.12]
import os
m=WhisperModel(os.environ.get("WHISPER_MODEL","medium.en"),device="cpu",compute_type="int8")
words=[];lines=[];ctx=""
for idx,(s,e) in enumerate(isl):
    s0=max(0,s-PAD); e0=min(len(a)/SR,e+PAD)
    seg=a[int(s0*SR):int(e0*SR)]
    segs,_=m.transcribe(seg,word_timestamps=True,language="en",beam_size=5,condition_on_previous_text=False,initial_prompt=ctx[-200:] or None)
    txt=[]
    for sg in segs:
        for w in sg.words:
            words.append({"w":w.word.strip(),"s":round(s0+w.start,3),"e":round(s0+w.end,3),"island":idx})
        txt.append(sg.text.strip())
    t=" ".join(txt); ctx+=" "+t
    lines.append(f"[{s:6.2f}-{e:6.2f}] {t}")
for i,w in enumerate(words): w["i"]=i
json.dump({"duration":len(a)/SR,"islands":isl,"words":words},open(out+".json","w"),indent=1)
open(out+".txt","w").write("\n".join(lines))
print("\n".join(lines))

"""Audio-only render of cuts.json, for fast verification. Usage: render_audio_preview.py audio.wav out.wav"""
import json,sys,subprocess
c=json.load(open("cuts.json")); src,out=sys.argv[1],sys.argv[2]; F=0.008
parts=[];labels=[]
for i,s in enumerate(c["segments"]):
    d=s["e"]-s["s"]
    parts.append(f"[0:a]atrim={s['s']:.4f}:{s['e']:.4f},asetpts=PTS-STARTPTS,afade=t=in:d={F},afade=t=out:st={max(0,d-F):.4f}:d={F}[a{i}]"); labels.append(f"[a{i}]")
fc=";".join(parts)+";"+"".join(labels)+f"concat=n={len(labels)}:v=0:a=1[o]"
subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-filter_complex",fc,"-map","[o]",out],check=True)

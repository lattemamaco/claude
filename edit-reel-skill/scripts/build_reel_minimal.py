"""Minimal style build: one-word heavy captions, typewriter hook, MAD RESPECT / HOLY COW cards, cow sticker, synthesized SFX.
Usage: build_reel_minimal.py raw.mp4 final_minimal.mp4   (needs cuts.json, build/fonts/Poppins-ExtraBold.ttf, sfx/*.wav)"""
import json, subprocess, sys, re, os, wave
import numpy as np
from PIL import ImageFont
SRC,OUT=sys.argv[1],sys.argv[2]
W,H,FPS=1080,1920,30; ZOOM=1.10; FACE=(0.49,0.41); SW,SH=720,1280
FONT="build/fonts/Poppins-ExtraBold.ttf"; GOLD_BGR="&H3DC8FF&"
K=0.554   # libass renders Poppins at 0.554 of its nominal size, so ASS \\fs = wanted_px / K
HOOK=["i did 3 days alone.","you do it for life."]
CAP_Y=1425; HOOK_Y=252
C=json.load(open("cuts.json")); words=C["words"]; segs=C["segments"]; total=C["total"]
os.makedirs("build",exist_ok=True)
norm=lambda s:re.sub(r"[^a-z0-9' ]","",s.lower())
nw=[norm(w["w"]).strip() for w in words]
def find(phrase):
    p=phrase.split()
    for i in range(len(nw)-len(p)+1):
        if nw[i:i+len(p)]==p: return i,i+len(p)-1
    raise SystemExit("phrase not found: "+phrase)
def fw(text,size): return ImageFont.truetype(FONT,size).getlength(text)
# ---------------- special moments
mr=find("mad respect"); hc=find("holy cow")
mad_s=words[mr[0]]["s"]; mad_e=words[mr[1]]["e"]
holy_s=words[hc[0]]["s"]
hold_seg=[s for s in segs if s["hold"]>0]
hold0=(hold_seg[0]["o"]+hold_seg[0]["e"]-hold_seg[0]["s"]) if hold_seg else words[hc[1]]["e"]; hold1=hold0+(hold_seg[0]["hold"] if hold_seg else 0)
special={}   # word index -> None (suppressed single word)
for i in list(range(mr[0],mr[1]+1))+list(range(hc[0],hc[1]+1)): special[i]=True
# ---------------- captions + hook (ASS)
PROT={"i","i'm","i'll","i've","i'd"}
def ts(t):
    t=max(0,t); return f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
ass=["[Script Info]","ScriptType: v4.00+",f"PlayResX: {W}",f"PlayResY: {H}","WrapStyle: 2","ScaledBorderAndShadow: yes","",
"[V4+ Styles]","Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
"Style: Default,Poppins ExtraBold,118,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,0,0,1,0,5,5,60,60,0,1","",
"[Events]","Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
sfx=[]   # (time, name, peak_dbfs_pre_gain)
# hook typewriter
T0=0.25; STEP=0.05; hook_end=3.2; t=T0; hx=[]
for li,line in enumerate(HOOK):
    size=64; x=(W-fw(line,size))/2; y=HOOK_Y+li*74
    for k in range(1,len(line)+1):
        st=t+(k-1)*STEP; last=(k==len(line))
        en=hook_end if last else st+STEP
        fad="{\\fad(0,300)}" if last else ""
        ass.append(f"Dialogue: 1,{ts(st)},{ts(en)},Default,,0,0,0,,{{\\an7\\pos({x:.0f},{y})\\fs{int(size/K)}}}{fad}{line[:k]}")
        if line[k-1]!=" ": sfx.append((st,"tick",-34))
    t+=len(line)*STEP; sfx.append((t,"ding",-35)); t+=0.18
# captions: one word at a time
toks=[]
for n,w in enumerate(words):
    raw=w["w"]; core=re.sub(r"^[^\w']+|[^\w']+$","",raw)
    if not core: continue
    nxt=words[n+1] if n+1<len(words) else None
    keep_p= nxt is not None and nxt.get("i",-9)==w.get("i",-1)+1
    pm=re.search(r"[,.?!]+$",raw); punct=(pm.group(0)[-1] if pm and keep_p else "")
    low=core.lower()
    t_=core if low in PROT or low.split("'")[0]=="i" else core.lower()
    if low in ("god","lord"): t_=core.capitalize()
    toks.append({"n":n,"t":t_+punct,"s":w["s"],"e":w["e"]})
for j,k in enumerate(toks):
    if k["n"] in special: continue
    nxt=toks[j+1] if j+1<len(toks) else None
    en=nxt["s"] if nxt and nxt["s"]-k["e"]<0.25 else k["e"]+0.12
    en=max(en,k["s"]+0.08)
    fs=int(min(86,86*900/max(fw(k["t"],86),1))/K)
    ass.append(f"Dialogue: 0,{ts(k['s'])},{ts(en)},Default,,0,0,0,,{{\\an5\\pos(540,{CAP_Y})\\fs{fs}\\fscx86\\fscy86\\t(0,90,\\fscx100\\fscy100)}}{k['t']}")
def card(text,st,en,sfx_list):
    fs=int(min(100,100*820/fw(text,100))/K)
    ass.append(f"Dialogue: 2,{ts(st)},{ts(en)},Default,,0,0,0,,{{\\an5\\pos(540,{CAP_Y-8})\\fs{fs}\\c{GOLD_BGR}\\fscx55\\fscy55\\t(0,110,\\fscx114\\fscy114)\\t(110,210,\\fscx100\\fscy100)}}{text}")
card("MAD RESPECT",mad_s-0.02,min(mad_e+0.30,words[mr[1]+1]["s"]+0.05),sfx)
card("HOLY COW",holy_s-0.02,hold1,sfx)
sfx+= [(mad_s-0.03,"swoosh",-34),(words[mr[1]]["s"]+0.02,"chime",-37),
       (holy_s-0.03,"swoosh",-34),(holy_s+0.0,"boing",-31),(hold0+0.04,"moo",-25)]
# gentle chimes on the warm moments
for ph,db in [("gave it to god",-37),("i see you",-36),("doing an amazing",-36),("don't forget it",-35)]:
    try: a,b=find(ph)
    except SystemExit: continue
    if ph=="doing an amazing": a+=2
    if ph=="don't forget it": a+=1
    sfx.append((words[a]["s"],"chime",db))
open("build/captions_min.ass","w").write("\n".join(ass))
# ---------------- cow sticker frames
cow_start=holy_s-0.02; cow_end=hold1+0.35; cow_T=cow_end-cow_start
subprocess.run([sys.executable,"-I","scripts/make_cow.py",f"{cow_T:.2f}","build/cow"],check=True,stdout=subprocess.DEVNULL)
# ---------------- audio: voice -> mix sfx -> gain + limiter to -14 LUFS
F=0.008; ap=[];al=[]
for i,s in enumerate(segs):
    d=s["e"]-s["s"]; pad=f",apad=pad_dur={s['hold']}" if s["hold"] else ""
    ap.append(f"[0:a]atrim={s['s']:.4f}:{s['e']:.4f},asetpts=PTS-STARTPTS,afade=t=in:d={F},afade=t=out:st={max(0,d-F):.4f}:d={F}{pad}[a{i}]"); al.append(f"[a{i}]")
subprocess.run(["ffmpeg","-v","error","-y","-i",SRC,"-filter_complex",";".join(ap)+";"+"".join(al)+f"concat=n={len(al)}:v=0:a=1[o]","-map","[o]","-ar","48000","-ac","1","build/a_voice.wav"],check=True)
voice=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i","build/a_voice.wav","-f","s16le","-ac","1","-ar","48000","-"],capture_output=True).stdout,dtype=np.int16).astype(np.float32)/32768
mix=voice.copy()
def load(n):
    w=wave.open(f"sfx/{n}.wav"); return np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768
rng=np.random.default_rng(3); cache={}
for t_,name,db in sfx:
    x=cache.setdefault(name,load(name)); x=x/(np.abs(x).max()+1e-9)*10**(db/20)
    if name=="tick": x=x*rng.uniform(0.75,1.15)
    o=int(max(0,t_)*48000); seg=x[:max(0,len(mix)-o)]; mix[o:o+len(seg)]+=seg
import struct
def writewav(p,a):
    with wave.open(p,"wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes((np.clip(a,-1,1)*32767).astype(np.int16).tobytes())
writewav("build/a_mix.wav",mix)
def lufs(f):
    r=subprocess.run(["ffmpeg","-hide_banner","-i",f,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
    tail=r[r.rindex("Summary"):]; return float(re.search(r"I:\s+(-?[\d.]+) LUFS",tail).group(1)),float(re.search(r"Peak:\s+(-?[\d.]+) dBFS",tail).group(1))
g=-14-lufs("build/a_mix.wav")[0]
for it in range(4):
    subprocess.run(["ffmpeg","-v","error","-y","-i","build/a_mix.wav","-af",f"volume={g:.2f}dB,alimiter=limit=0.80:attack=2:release=40:level=false","-ar","48000","build/a_norm.wav"],check=True)
    l,pk=lufs("build/a_norm.wav")
    if abs(l+14)<0.25: break
    g+=-14-l
print("audio",l,"LUFS peak",pk)
# ---------------- video pass 1
# emphasis zooms: smooth punch-in only on important phrases (everything else stays at the original framing)
def span(a_ph,b_ph=None,pre=0.05,post=0.25,amp=0.10,minlen=1.3):
    i0,i1=find(a_ph); j1=find(b_ph)[1] if b_ph else i1
    st=words[i0]["s"]-pre; en=words[j1]["e"]+post
    return {"a":st,"b":max(en,st+minlen),"amp":amp}
WIN=[span("mad respect",amp=0.10),span("ugly cry",amp=0.08),span("gave it to god",amp=0.08),span("whole entire life",amp=0.08),
     span("i see you","i feel you",amp=0.10),span("doing an amazing job",amp=0.09),span("most importantly god sees you",amp=0.08),span("don't forget it",amp=0.10)]
WIN.append({"a":holy_s-0.05,"b":hold1+0.15,"amp":0.12})
ZOOMS=os.environ.get("REEL_ZOOMS","0")=="1"   # creator said no zoom-ins: off by default
if not ZOOMS: WIN=[]
WIN.sort(key=lambda w:w["a"])
def zexpr(o,dur):
    parts=[]
    for k,w in enumerate(WIN):
        if w["b"]<o-0.3 or w["a"]>o+dur+0.3: continue
        T=f"(t+{o:.3f})"
        parts.append(f"st({k},min(max(({T}-{w['a']:.3f})/0.18,0),1)*min(max(({w['b']:.3f}-{T})/0.24,0),1))*0+{w['amp']}*ld({k})*ld({k})*(3-2*ld({k}))")
    return "1+"+("+".join(f"({p})" for p in parts) if parts else "0")
SHARP="hqdn3d=1.5:1.5:3:3"; POST="unsharp=5:5:1.3:3:3:0.0,unsharp=3:3:0.6:3:3:0.0,setsar=1"
import shutil; shutil.rmtree("build/seg",ignore_errors=True); os.makedirs("build/seg"); lst=[]
for i,s_ in enumerate(segs):
    d=s_["e"]-s_["s"]; h=s_["hold"]; o0=round(s_["o"]*FPS); o1=round((s_["o"]+d+h)*FPS); n=max(1,o1-o0)
    pad=f",tpad=stop_mode=clone:stop_duration={h}" if h else ""
    Z=zexpr(s_["o"],d+h)
    if Z=="1+0": scl=f"scale={W}:{H}:flags=lanczos+accurate_rnd"
    else: scl=f"scale=w='trunc({W}*({Z})/2)*2':h='trunc({H}*({Z})/2)*2':eval=frame:flags=lanczos+accurate_rnd,crop={W}:{H}:x='(iw-{W})*{FACE[0]}':y='(ih-{H})*{FACE[1]}'"
    f=f"build/seg/s{i:03d}.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{s_['s']:.4f}","-i",SRC,"-vf",f"fps={FPS}:round=near{pad},{SHARP},{scl},{POST}","-frames:v",str(n),
      "-an","-c:v","libx264","-preset","fast","-crf","10","-pix_fmt","yuv420p","-r",str(FPS),f],check=True); lst.append(f"file 'seg/s{i:03d}.mp4'")
open("build/concat.txt","w").write("\n".join(lst))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i","build/concat.txt","-c","copy","build/base.mp4"],check=True)
# ---------------- pass 2: cow sticker + captions
COWX,COWY=15,225
fc=(f"[1:v]format=rgba,setpts=PTS+{cow_start:.3f}/TB[cow];"
    f"[0:v][cow]overlay=x={COWX}:y={COWY}:eof_action=pass:enable='between(t,{cow_start:.3f},{cow_end:.3f})'[b];"
    f"[b]ass=build/captions_min.ass:fontsdir=build/fonts[v]")
subprocess.run(["ffmpeg","-v","error","-y","-i","build/base.mp4","-framerate",str(FPS),"-i","build/cow/%03d.png","-i","build/a_norm.wav","-filter_complex",fc,"-map","[v]","-map","2:a",
 "-c:v","libx264","-preset","medium","-crf","21","-maxrate","8M","-bufsize","16M","-pix_fmt","yuv420p","-r",str(FPS),"-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv",
 "-c:a","aac","-b:a","192k","-ar","48000","-ac","2","-t",f"{total:.3f}","-movflags","+faststart",OUT],check=True)
json.dump({"mad":[mad_s,mad_e],"holy":holy_s,"hold":[hold0,hold1],"cow":[cow_start,cow_end],"sfx":[[round(a,2),b,c] for a,b,c in sorted(sfx)]},open("build/min_meta.json","w"),indent=1)
print("done",OUT,total)

"""Build the reel from cuts.json + overlays.json. Usage: build_reel.py raw.mp4 final.mp4
Pipeline: punch-in cuts -> overlays (PNG) -> ASS captions -> loudnorm -14 LUFS -> H.264/AAC 1080x1920 30fps."""
import json, subprocess, sys, re, os
from PIL import Image, ImageDraw, ImageFont
SRC, OUT = sys.argv[1], sys.argv[2]
W,H,FPS=1080,1920,30
GOLD=(255,200,61); ZOOM=1.10; FACE=(0.49,0.41); SW,SH=720,1280
FONT="/usr/share/fonts/opentype/inter/Inter-Bold.otf"
C=json.load(open("cuts.json")); OV=json.load(open("overlays.json")); words=C["words"]; segs=C["segments"]
os.makedirs("build",exist_ok=True)
norm=lambda s:re.sub(r"[^a-z0-9' ]","",s.lower().replace("’","'"))
nw=[norm(w["w"]).strip() for w in words]
def find(phrase,n=1):
    p=phrase.split(); c=0
    for i in range(len(nw)-len(p)+1):
        if nw[i:i+len(p)]==p:
            c+=1
            if c==n: return i,i+len(p)-1
    return None
# ---------- overlays timing
ovs=[]
for o in OV:
    if "t" in o: ovs.append(dict(o,start=o["t"])); continue
    r=find(o["at"],o.get("n",1))
    if not r: print("NOT FOUND:",o["at"]); continue
    ovs.append(dict(o,start=max(0,words[r[0]]["s"]-0.05)))
ovs.sort(key=lambda o:o["start"])
for a,b in zip(ovs,ovs[1:]):
    if a["start"]+a["dur"]>b["start"]-0.05: a["dur"]=max(0.5,b["start"]-0.05-a["start"])
for o in ovs: o["dur"]=max(0.5,min(o["dur"],C["total"]-0.08-o["start"]))
# ---------- overlay images
def draw_rich(text,size,fill=(255,255,255)):
    f=ImageFont.truetype(FONT,size); parts=re.split(r"(\*[^*]+\*)",text); items=[]
    for p in parts:
        if not p: continue
        hi=p.startswith("*"); t=p.strip("*"); items.append((t,GOLD if hi else fill,f.getlength(t)))
    return f,items,sum(i[2] for i in items)
def make_png(o,k):
    st=o["style"]
    size={"pill":66,"stat":92,"hook":72}[st]; lines=o["text"].split("|")
    rich=[draw_rich(l,size) for l in lines]; tw=max(r[2] for r in rich)
    padx,pady=(46,26) if st!="hook" else (44,30); lh=int(size*1.28)
    w=int(tw+2*padx); h=int(lh*len(lines)+2*pady-(lh-size)*0.4)
    sc=2; img=Image.new("RGBA",(w*sc+60,h*sc+60),(0,0,0,0)); d=ImageDraw.Draw(img)
    d.rounded_rectangle((30,30,30+w*sc,30+h*sc),radius=int((44 if st=="pill" else 56)*sc/2),fill=(16,16,20,222))
    for li,(f,items,l) in enumerate(rich):
        fs=ImageFont.truetype(FONT,size*sc); x=30+(w*sc-l*sc)/2; y=30+pady*sc+li*lh*sc-int(size*0.10*sc)
        for t,col,ln in items:
            d.text((x,y),t,font=fs,fill=col); x+=ln*sc
    img=img.resize((img.width//sc,img.height//sc),Image.LANCZOS)
    path=f"build/ov{k:02d}.png"; img.save(path); return path,img.size
# vertical centre of each style (output px). Safe zone: 250..1520
YC={"pill":1295,"stat":1295,"hook":395}
# ---------- captions (ASS)
PROT={"i","i'm","i'll","i've","i'd","god","lord"}
toks=[]; newsent=True
for w in words:
    raw=w["w"]; clean=re.sub(r"^[^\w']+|[^\w']+$","",raw)
    if not clean: continue
    if newsent or clean.lower() in PROT or clean.lower().split("'")[0]=="i": t=clean[0].upper()+clean[1:] if newsent or clean.lower().startswith("i") else clean
    else: t=clean.lower()
    if clean.lower() in ("god","lord"): t=clean.capitalize()
    toks.append({"t":t,"s":w["s"],"e":w["e"],"brk":bool(re.search(r"[.,?!]$",raw))})
    newsent=bool(re.search(r"[.?!]$",raw))
groups=[];cur=[]
for k in toks:
    cur.append(k)
    if len(cur)>=3 or sum(len(x["t"])+1 for x in cur)>=19 or k["brk"] and len(cur)>=2 or re.search(r"[.?!]",k["t"]) :
        groups.append(cur);cur=[]
if cur: groups.append(cur)
for i,g in enumerate(groups):  # merge lonely single words into previous group when short
    pass
def ts(t):
    t=max(0,t); h=int(t//3600);m=int(t%3600//60);s=t%60; return f"{h}:{m:02d}:{s:05.2f}"
ass=["[Script Info]","ScriptType: v4.00+",f"PlayResX: {W}",f"PlayResY: {H}","WrapStyle: 2","ScaledBorderAndShadow: yes","",
"[V4+ Styles]","Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
"Style: Default,Inter,80,&H00FFFFFF,&H00FFFFFF,&H00141414,&H96000000,1,0,0,0,100,100,0,0,1,7,2,2,70,70,415,1","",
"[Events]","Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
HI="{\\c&H3DC8FF&}"; LO="{\\c&HFFFFFF&}"
for gi,g in enumerate(groups):
    gend=g[-1]["e"]+0.10
    if gi+1<len(groups): gend=min(gend,groups[gi+1][0]["s"])
    for ki,k in enumerate(g):
        s=k["s"]; e=g[ki+1]["s"] if ki+1<len(g) else gend
        if gi>0 and ki==0: s=max(s,groups[gi-1][-1]["e"]*0)  # keep word start
        e=max(e,s+0.06)
        text=" ".join((HI+x["t"]+LO) if j==ki else x["t"] for j,x in enumerate(g))
        ass.append(f"Dialogue: 0,{ts(s)},{ts(e)},Default,,0,0,0,,{text}")
open("build/captions.ass","w").write("\n".join(ass))
# ---------- audio
F=0.008; ap=[];al=[]
for i,s in enumerate(segs):
    d=s["e"]-s["s"]
    ap.append(f"[0:a]atrim={s['s']:.4f}:{s['e']:.4f},asetpts=PTS-STARTPTS,afade=t=in:d={F},afade=t=out:st={max(0,d-F):.4f}:d={F}[a{i}]"); al.append(f"[a{i}]")
afc=";".join(ap)+";"+"".join(al)+f"concat=n={len(al)}:v=0:a=1[o]"
subprocess.run(["ffmpeg","-v","error","-y","-i",SRC,"-filter_complex",afc,"-map","[o]","-ar","48000","build/a_raw.wav"],check=True)
def lufs(f):
    r=subprocess.run(["ffmpeg","-hide_banner","-i",f,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
    tail=r[r.rindex("Summary"):]; return float(re.search(r"I:\s+(-?[\d.]+) LUFS",tail).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS",tail).group(1))
m0,_=lufs("build/a_raw.wav"); g=-14-m0
for it in range(4):   # gain + brickwall limiter at -1.5 dBTP, iterate until integrated loudness is -14
    subprocess.run(["ffmpeg","-v","error","-y","-i","build/a_raw.wav","-af",f"volume={g:.2f}dB,alimiter=limit=0.80:attack=2:release=40:level=false","-ar","48000","build/a_norm.wav"],check=True)
    l,pk=lufs("build/a_norm.wav")
    if abs(l+14)<0.25: break
    g+= -14-l
m={"input_i":m0}
print("final audio",l,"LUFS, peak",pk)
print("loudnorm measured",m["input_i"],"LUFS ->",-14)
# ---------- video
ch=int(round(SH/ZOOM/2)*2); cw=int(round(ch*9/16/2)*2)
cx=int(min(max(FACE[0]*SW-cw/2,0),SW-cw)); cy=int(min(max(FACE[1]*SH-ch/2,0),SH-ch))
# pass 1: one small ffmpeg per segment (keeps memory low), then concat
os.makedirs("build/seg",exist_ok=True); lst=[]
for i,s_ in enumerate(segs):
    o0=round(s_["o"]*FPS); o1=round((s_["o"]+s_["e"]-s_["s"])*FPS); n=max(1,o1-o0)
    crop="" if i%2==0 else f"crop={cw}:{ch}:{cx}:{cy},"
    f=f"build/seg/s{i:03d}.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{s_['s']:.4f}","-i",SRC,"-vf",f"{crop}scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS}:round=near","-frames:v",str(n),
      "-an","-c:v","libx264","-preset","fast","-crf","12","-pix_fmt","yuv420p","-r",str(FPS),f],check=True); lst.append(f"file 'seg/s{i:03d}.mp4'")
open("build/concat.txt","w").write("\n".join(lst))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i","build/concat.txt","-c","copy","build/base.mp4"],check=True)
chain="[0:v]null[base]"
inputs=["-i","build/base.mp4"]; cur="base"; k=0; meta=[]
for o in ovs:
    path,(pw,ph)=make_png(o,k); D=o["dur"]; S=o["start"]; Y=YC[o["style"]]-ph/2
    inputs+=["-loop","1","-framerate",str(FPS),"-t",f"{D:.2f}","-i",path]
    chain+=f";[{k+1}:v]format=rgba,fade=t=in:st=0:d=0.15:alpha=1,fade=t=out:st={D-0.15:.2f}:d=0.15:alpha=1,setpts=PTS+{S:.3f}/TB[ov{k}]"
    chain+=f";[{cur}][ov{k}]overlay=x=(W-w)/2:y='{Y:.0f}+18*max(0,1-(t-{S:.3f})/0.15)':eof_action=pass:enable='between(t,{S:.3f},{S+D:.3f})'[b{k}]"
    cur=f"b{k}"; meta.append({"text":o["text"],"start":round(S,2),"end":round(S+D,2),"y":round(Y),"h":ph,"style":o["style"]}); k+=1
chain+=f";[{cur}]ass=build/captions.ass:fontsdir=/usr/share/fonts/opentype/inter[vout]"
json.dump({"overlays":meta,"zoom_crop":[cw,ch,cx,cy]},open("build/overlay_meta.json","w"),indent=1)
open("build/filter.txt","w").write(chain)
total=C["total"]
cmd=["ffmpeg","-v","error","-y"]+inputs+["-i","build/a_norm.wav","-filter_complex_script","build/filter.txt","-map","[vout]","-map",f"{k+1}:a",
 "-c:v","libx264","-preset","medium","-crf","18","-pix_fmt","yuv420p","-r",str(FPS),"-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv",
 "-c:a","aac","-b:a","192k","-ar","48000","-t",f"{total:.3f}","-movflags","+faststart",OUT]
subprocess.run(cmd,check=True)
print("done",OUT)

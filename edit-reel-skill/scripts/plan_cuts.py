"""Build the cut plan. Usage: plan_cuts.py [--no-optional] 
Reads transcript.json, decisions.json, audio.wav. Writes cuts.json, cut_list.md, clean_script.txt"""
import json, sys, subprocess, numpy as np
SR=16000; HOP=160; FR=HOP/SR; SIL=-60.0
KEEP_PAUSE=0.05      # seconds of silence kept on each side of a trimmed pause
MIN_PAUSE=0.30
use_optional = "--no-optional" not in sys.argv
T=json.load(open("transcript.json")); D=json.load(open("decisions.json"))
a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i","audio.wav","-f","s16le","-ac","1","-ar",str(SR),"-"],capture_output=True).stdout,dtype=np.int16).astype(np.float32)/32768
n=len(a)//HOP
db=20*np.log10(np.sqrt((a[:n*HOP].reshape(n,HOP)**2).mean(1)+1e-12))
dur=len(a)/SR
fi=lambda t:int(max(0,min(n-1,round(t/FR))))
words=[dict(w) for w in T["words"]]
for w in words:   # whisper leaks into the padding around each island: clamp to the island
    isl=T["islands"][w["island"]]; w["s"]=max(w["s"],isl[0]); w["e"]=min(max(w["e"],w["s"]+0.02),isl[1])
phantom=set(D["phantom"])|{w["i"] for w in words if not any(c.isalnum() for c in w["w"])}
for r in D["replace"]:
    i,j=r["range"]; s=words[i]["s"]; e=words[j]["e"]; toks=r["text"].split(); L=sum(len(t) for t in toks); t0=s
    new=[]
    for t in toks:
        d=(e-s)*len(t)/L; new.append({"w":t,"s":round(t0,3),"e":round(t0+d,3),"island":words[i]["island"],"i":-1}); t0+=d
    for k in range(i,j+1): phantom.add(k)
    words+=[dict(x,i=1000+i*10+m) for m,x in enumerate(new)]
# order words by time, drop phantom
live=[w for w in words if w["i"] not in phantom]
live.sort(key=lambda w:w["s"])
dropset={}
for d in D["drops"]:
    if d.get("optional") and not use_optional: continue
    for k in range(d["range"][0],d["range"][1]+1): dropset[k]=d
for w in live: w["drop"]=dropset.get(w["i"])

def snap_start(t,lo):
    w0=max(lo,t-0.30); w1=t+0.05
    f0,f1=fi(w0),fi(w1)
    sil=[f for f in range(f0,f1+1) if db[f]<SIL]
    if sil:
        # latest silent frame before onset, then leave 40ms of pad before speech
        last=max(sil); 
        # find where speech resumes after 'last'
        f=last
        while f<n-1 and db[f+1]<SIL: f+=1
        return max(w0,(f+1)*FR-0.04)
    f=min(range(fi(t-0.12),fi(t+0.03)+1),key=lambda x:db[x]); return (f+0.5)*FR+0.005
def snap_end(t,hi):
    w0=t-0.05; w1=min(hi,t+0.30)
    f0,f1=fi(w0),fi(w1)
    sil=[f for f in range(f0,f1+1) if db[f]<SIL]
    if sil:
        f=min(sil)
        while f>0 and db[f-1]<SIL: f-=1   # start of that silent run
        return min(w1,max(w0,f*FR+0.04))
    f=min(range(fi(t-0.03),fi(t+0.12)+1),key=lambda x:db[x]); return (f+0.5)*FR-0.005

kept=[w for w in live if not w["drop"]]
# runs of kept words between drops
runs=[];cur=[]
for w in live:
    if w["drop"]:
        if cur: runs.append(cur); cur=[]
    else: cur.append(w)
if cur: runs.append(cur)
segs=[]
for r in runs:
    idx=live.index(r[0]); idx2=live.index(r[-1])
    lo=live[idx-1]["e"] if idx>0 else 0.0
    hi=live[idx2+1]["s"] if idx2+1<len(live) else dur
    segs.append([snap_start(r[0]["s"],lo),snap_end(r[-1]["e"],hi),r])
# trim long pauses inside each run
final=[];pauses=[]
HOLDS={h["after_word"]:h["dur"] for h in D.get("holds",[])}
for s,e,r in segs:
    f0,f1=fi(s),fi(e); f=f0; cuts=[]
    while f<=f1:
        if db[f]<SIL:
            g=f
            while g<=f1 and db[g]<SIL: g+=1
            if (g-f)*FR>=MIN_PAUSE: cuts.append((f*FR,g*FR))
            f=g
        else: f+=1
    p=s
    for c0,c1 in cuts:
        if c0<=s+0.01 or c1>=e-0.01: continue
        final.append([p,c0+KEEP_PAUSE,0]); pauses.append((c0,c1)); p=c1-KEEP_PAUSE
    final.append([p,e,HOLDS.get(r[-1]["i"],0)])
# map words to output time
out=0.0
for sg in final:
    sg.append(out); out+=sg[1]-sg[0]+sg[2]
total=out
def to_out(t):
    for s,e,h,o in final:
        if s-0.03<=t<=e+0.03: return o+max(0,min(t,e)-s)
    return None
cw=[]
for w in kept:
    m=(w["s"]+w["e"])/2; o=to_out(m)
    if o is None: continue
    cw.append({"w":w["w"],"s":round(o-(m-w["s"]),3),"e":round(o+(w["e"]-m),3),"i":w["i"]})
json.dump({"segments":[{"s":round(s,3),"e":round(e,3),"o":round(o,3),"hold":h} for s,e,h,o in final],"words":cw,"total":round(total,3)},open("cuts.json","w"),indent=1)
# human readable
L=["CUT LIST (raw timeline)\n"]
k=1
prev_end=None
runs_t=[(s,e) for s,e,_ in segs]
for d in D["drops"]:
    if d.get("optional") and not use_optional: continue
    ws=[w for w in live if w["i"] in range(d["range"][0],d["range"][1]+1)]
    if not ws: continue
    before=[x for x in segs if x[1]<=ws[0]["s"]+0.35 and x[1]>=ws[0]["s"]-0.5]
    t0=min([x[1] for x in segs if x[1]>=ws[0]["s"]-0.4] or [ws[0]["s"]])
    t1=max([x[0] for x in segs if x[0]<=ws[-1]["e"]+0.4] or [ws[-1]["e"]])
    txt=" ".join(w["w"] for w in ws)
    L.append(f"{k}. {ws[0]['s']:6.2f}s to {ws[-1]['e']:6.2f}s  [{d['kind'].upper()}{' / OPTIONAL' if d.get('optional') else ''}]  removes: \"{txt}\"\n   why: {d['why']}\n"); k+=1
L.append(f"\nPAUSES OVER {MIN_PAUSE}s TRIMMED (each keeps {2*KEEP_PAUSE:.2f}s): {len(pauses)} pauses, {sum(b-a for a,b in pauses)-len(pauses)*2*KEEP_PAUSE:.1f}s removed")
for a_,b_ in pauses: L.append(f"   {a_:6.2f}s to {b_:6.2f}s  ({b_-a_:.2f}s)")
L.append(f"\nRAW {dur:.1f}s  ->  CLEAN {total:.1f}s")
open("cut_list.md","w").write("\n".join(L))
open("clean_script.txt","w").write(" ".join(w["w"] for w in cw))
print("\n".join(L)); print("\nCLEAN SCRIPT:\n"+" ".join(w["w"] for w in cw))

"""Synthesise the sound effects (royalty free, no downloads). Writes sfx/*.wav at 48k mono.
To use a real recording instead, drop a file with the same name into sfx/ and re-run build (existing files are kept)."""
import numpy as np, wave, os
SR=48000; os.makedirs("sfx",exist_ok=True)
rng=np.random.default_rng(7)
def save(name,x,peak=0.9):
    if os.path.exists(f"sfx/{name}.wav") and os.environ.get("SFX_KEEP","1")=="1": return
    x=x/ (np.abs(x).max()+1e-9)*peak
    with wave.open(f"sfx/{name}.wav","wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype(np.int16).tobytes())
t=lambda d:np.arange(int(SR*d))/SR
def tick():   # typewriter key: short click plus a tiny body thump
    x=t(0.05); n=rng.standard_normal(len(x))*np.exp(-x/0.0018)
    n=np.convolve(n,[1,-0.9]) [:len(x)]            # high-pass flavour
    body=np.sin(2*np.pi*190*x)*np.exp(-x/0.008)*0.6
    ring=np.sin(2*np.pi*2300*x)*np.exp(-x/0.004)*0.3
    return n*0.7+body+ring
def ding():   # typewriter line-end bell
    x=t(0.9); return (np.sin(2*np.pi*2093*x)+0.4*np.sin(2*np.pi*4186*x*1.003)+0.15*np.sin(2*np.pi*6300*x))*np.exp(-x/0.28)
def chime(f=1318.5):  # soft two-note bell: f then fifth above
    out=np.zeros(int(SR*1.6))
    for k,(m,off) in enumerate([(1,0.0),(1.5,0.11)]):
        x=t(1.3); y=sum(a*np.sin(2*np.pi*f*m*p*x) for p,a in [(1,1),(2.0,0.32),(3.01,0.12),(4.2,0.05)])*np.exp(-x/0.42)
        y*=np.minimum(1,x/0.004)
        o=int(off*SR); out[o:o+len(y)]+=y*(1 if k==0 else 0.8)
    return out
def swoosh(d=0.42):  # filtered noise rising then falling
    n=int(SR*d); x=rng.standard_normal(n); X=np.fft.rfft(x); fr=np.fft.rfftfreq(n,1/SR)
    out=np.zeros(n); blk=1024; win=np.hanning(2*blk)
    for i in range(0,n-2*blk,blk):
        p=i/n; c=300*(14**p); seg=x[i:i+2*blk]*win; S=np.fft.rfft(seg); f=np.fft.rfftfreq(2*blk,1/SR)
        S*=np.exp(-0.5*((np.log(f+1)-np.log(c))/0.55)**2); out[i:i+2*blk]+=np.fft.irfft(S,2*blk)
    env=np.sin(np.pi*np.linspace(0,1,n))**1.6; return out*env
def boing(d=0.5):    # cartoon spring
    x=t(d); f=240+190*np.exp(-x*7)*np.cos(2*np.pi*13*x)+60*np.exp(-x*3)
    ph=2*np.pi*np.cumsum(f)/SR; y=(np.sin(ph)+0.35*np.sin(2*ph)+0.2*np.sin(3*ph))*np.exp(-x/0.22)
    return y*np.minimum(1,x/0.005)
def moo(d=1.15):     # synthetic cow: low harmonic buzz with moving vowel formants (mmm-ooo-awww)
    x=t(d); u=x/d
    f0=118+34*np.sin(np.pi*np.clip(u*1.15,0,1))**0.8-22*u**2+2.5*np.sin(2*np.pi*5.5*x)   # rise then sag, slight vibrato
    ph=2*np.pi*np.cumsum(f0)/SR
    F1=np.interp(u,[0,0.18,0.55,1],[250,380,520,560]); F2=np.interp(u,[0,0.18,0.55,1],[900,780,880,950]); F3=np.full_like(u,2400)
    y=np.zeros_like(x)
    for n in range(1,38):
        fn=n*f0
        g=(1.0*np.exp(-0.5*((fn-F1)/110)**2)+0.55*np.exp(-0.5*((fn-F2)/170)**2)+0.12*np.exp(-0.5*((fn-F3)/400)**2)+0.08)*n**-0.55
        y+=g*np.sin(n*ph+0.3*n)
    nasal=np.clip(1-u/0.18,0,1); y=y*(1-0.5*nasal)                      # darker start for the 'm'
    y*= (1+0.22*np.sin(2*np.pi*27*x))                                  # throaty growl
    env=np.minimum(1,x/0.09)*np.minimum(1,(d-x)/0.28)*(0.85+0.15*np.sin(np.pi*u))
    y=y*env+0.03*rng.standard_normal(len(x))*env
    return y
for name,sig in [("tick",tick()),("ding",ding()),("chime",chime()),("swoosh",swoosh()),("boing",boing()),("moo",moo())]: save(name,sig)
print(sorted(os.listdir("sfx")))

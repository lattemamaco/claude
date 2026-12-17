"""Draw a goofy cartoon cow head sticker with a MOO burst and write an animated PNG sequence.
Usage: make_cow.py duration_seconds outdir"""
import sys, math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
T=float(sys.argv[1]); out=sys.argv[2]; os.makedirs(out,exist_ok=True); FPS=30
S=2; N=600  # sprite size, supersample
FONT="build/fonts/Poppins-ExtraBold.ttf"
def sprite():
    im=Image.new("RGBA",(N*S,N*S),(0,0,0,0)); d=ImageDraw.Draw(im); k=S
    ink=(34,28,30,255); white=(255,255,255,255); pink=(255,168,184,255); cream=(240,214,160,255); black=(40,36,38,255)
    L=lambda *a:[v*k for v in a]
    # horns
    for sx in (-1,1):
        d.ellipse(L(300+sx*135-34,70,300+sx*135+34,190),fill=cream,outline=ink,width=7*k)
    # ears
    for sx in (-1,1):
        cx=300+sx*215
        d.ellipse(L(cx-70,185,cx+70,290),fill=white,outline=ink,width=7*k)
        d.ellipse(L(cx-42,205,cx+42,272),fill=pink)
    # head
    d.rounded_rectangle(L(135,110,465,470),radius=150*k,fill=white,outline=ink,width=8*k)
    # patches
    d.ellipse(L(300,125,430,285),fill=black)
    d.ellipse(L(150,170,215,260),fill=black)
    # forehead tuft
    d.pieslice(L(255,100,345,170),180,360,fill=black)
    # muzzle
    d.rounded_rectangle(L(170,350,430,500),radius=75*k,fill=pink,outline=ink,width=8*k)
    for sx in (-1,1): d.ellipse(L(300+sx*52-17,392,300+sx*52+17,430),fill=(120,50,70,255))
    # tongue hanging out
    d.rounded_rectangle(L(268,455,332,545),radius=30*k,fill=(255,92,120,255),outline=ink,width=6*k)
    d.line(L(300,470,300,520),fill=(200,50,80,255),width=4*k)
    d.arc(L(235,430,365,490),20,160,fill=ink,width=6*k)
    # googly eyes: one big looking up-left, one small cross-eyed
    for cx,cy,r,px,py,pr in [(237,262,52,-14,-18,22),(366,258,40,10,6,16)]:
        d.ellipse(L(cx-r,cy-r,cx+r,cy+r),fill=white,outline=ink,width=7*k)
        d.ellipse(L(cx+px-pr,cy+py-pr,cx+px+pr,cy+py+pr),fill=ink)
        d.ellipse(L(cx+px-pr*0.35,cy+py-pr*0.6,cx+px+pr*0.1,cy+py-pr*0.1),fill=white)
    # raised brow
    d.line(L(190,205,262,188),fill=ink,width=8*k)
    # MOO burst
    cx,cy=470,95; pts=[]
    for i in range(24):
        a=math.pi*2*i/24; r=100 if i%2==0 else 62; pts.append((cx+r*math.cos(a),cy+r*math.sin(a)*0.8))
    d.polygon([(x*k,y*k) for x,y in pts],fill=(255,200,61,255),outline=ink)
    f=ImageFont.truetype(FONT,52*k); tw=d.textlength("MOO!",font=f)
    d.text((cx*k-tw/2,(cy-38)*k),"MOO!",font=f,fill=ink)
    # white sticker outline
    a=im.split()[3]; grow=a.filter(ImageFilter.MaxFilter(2*14*k+1)).filter(ImageFilter.GaussianBlur(k))
    base=Image.new("RGBA",im.size,(255,255,255,0)); base.putalpha(grow); base=Image.composite(Image.new("RGBA",im.size,(255,255,255,255)),base,grow)
    base.alpha_composite(im)
    return base.resize((N,N),Image.LANCZOS)
sp=sprite(); nfr=int(T*FPS)
for i in range(nfr):
    t=i/FPS
    s=1-math.exp(-9*t)*math.cos(20*t) if t<T-0.2 else max(0.001,1-((t-(T-0.2))/0.2))   # bouncy pop in, quick shrink out
    rot=9*math.sin(2*math.pi*2.6*t)*math.exp(-0.6*t)
    w=max(2,int(N*0.56*max(s,0.01)))
    fr=sp.resize((w,w),Image.LANCZOS).rotate(rot,expand=True,resample=Image.BICUBIC)
    canvas=Image.new("RGBA",(520,520),(0,0,0,0)); canvas.alpha_composite(fr,((520-fr.width)//2,(520-fr.height)//2))
    canvas.save(f"{out}/{i:03d}.png")
print(nfr,"frames")

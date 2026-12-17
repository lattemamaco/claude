"""Turn a cow photo (white background) into an animated sticker with a MOO burst. Usage: make_cow.py duration outdir [photo.jpg]
Cutout: flood fill from the borders. Output: PNG sequence 520x520 at 30fps (bouncy pop in, wiggle, shrink out)."""
import sys, math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
T=float(sys.argv[1]); out=sys.argv[2]; photo=sys.argv[3] if len(sys.argv)>3 else "assets/cow_photo.jpg"
os.makedirs(out,exist_ok=True); FPS=30; FONT="build/fonts/Poppins-ExtraBold.ttf"
im=Image.open(photo).convert("RGB"); w=im.copy()
for pt in [(2,2),(im.width-3,2),(2,im.height-3),(im.width-3,im.height-3),(im.width//2,4),(4,im.height//2),(im.width-5,im.height//2)]:
    if w.getpixel(pt)[0]>235: ImageDraw.floodfill(w,pt,(255,0,255),thresh=9)
a=np.array(w); bg=(a[:,:,0]==255)&(a[:,:,1]==0)&(a[:,:,2]==255)
alpha=Image.fromarray(((~bg)*255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
cut=im.convert("RGBA"); cut.putalpha(alpha)
# head and shoulders, fade the lower edge so the crop looks intentional
box=(150,55,525,420); head=cut.crop(box); hw,hh=head.size
fade=np.ones((hh,hw),np.float32); fade[hh-80:,:]=np.linspace(1,0,80)[:,None]
ha=np.array(head.split()[3]).astype(np.float32)*fade; head.putalpha(Image.fromarray(ha.astype(np.uint8)))
S=2; N=520
sp=Image.new("RGBA",(N*S,N*S),(0,0,0,0))
big=head.resize((int(hw*1.05*S),int(hh*1.05*S)),Image.LANCZOS)
ox,oy=(40*S,110*S); sp.alpha_composite(big,(ox,oy))
# burst
d=ImageDraw.Draw(sp); cx,cy=410,95; pts=[]
for i in range(24):
    ang=math.pi*2*i/24; r=105 if i%2==0 else 66; pts.append(((cx+r*math.cos(ang))*S,(cy+r*math.sin(ang)*0.8)*S))
d.polygon(pts,fill=(255,200,61,255),outline=(34,28,30,255))
f=ImageFont.truetype(FONT,54*S); tw=d.textlength("MOO!",font=f); d.text((cx*S-tw/2,(cy-44)*S),"MOO!",font=f,fill=(34,28,30,255))
# white sticker edge + soft shadow
al=sp.split()[3]; grow=al.filter(ImageFilter.MaxFilter(2*12*S+1)).filter(ImageFilter.GaussianBlur(S))
edge=Image.new("RGBA",sp.size,(255,255,255,255)); edge.putalpha(grow)
sh=Image.new("RGBA",sp.size,(0,0,0,110)); sh.putalpha(grow.filter(ImageFilter.GaussianBlur(10*S)).point(lambda v:int(v*0.45)))
base=Image.new("RGBA",sp.size,(0,0,0,0)); base.alpha_composite(sh,(0,8*S)); base.alpha_composite(edge); base.alpha_composite(sp)
base=base.resize((N,N),Image.LANCZOS); n=int(T*FPS)
for i in range(n):
    t=i/FPS
    s=1-math.exp(-9*t)*math.cos(20*t) if t<T-0.2 else max(0.001,1-((t-(T-0.2))/0.2))
    rot=7*math.sin(2*math.pi*2.4*t)*math.exp(-0.5*t)
    wd=max(2,int(N*0.80*max(s,0.01)))
    fr=base.resize((wd,wd),Image.LANCZOS).rotate(rot,expand=True,resample=Image.BICUBIC)
    cv=Image.new("RGBA",(N,N),(0,0,0,0)); cv.alpha_composite(fr,((N-fr.width)//2,(N-fr.height)//2)); cv.save(f"{out}/{i:03d}.png")
print(n,"frames")

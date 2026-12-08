#!/usr/bin/env python3
"""Style 1 PRO thumbnail pair (navy + gold, Islamic geometric pattern, glow, gold-gradient hook, face-free).
Usage: thumbnail.py "Hook A" "Hook B" outprefix ["Top label"] ["Subtitle"]
Pillow only (+numpy-free), no network. Output outprefix_A.png (centred layout), outprefix_B.png (lower-third layout), 1080x1920."""
import sys, math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
W,H=1080,1920
NOTO='/usr/share/fonts/truetype/noto/'
def F(name,size):
    for p in (NOTO+name,'/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'):
        try: return ImageFont.truetype(p,size)
        except Exception: pass
    return ImageFont.load_default()
def background():
    im=Image.new('RGB',(W,H))
    px=ImageDraw.Draw(im)
    for y in range(H):
        t=y/H; px.line([(0,y),(W,y)],fill=(int(6+8*t),int(12+14*t),int(34+34*t)))
    # radial glow
    glow=Image.new('L',(W,H),0); g=ImageDraw.Draw(glow)
    g.ellipse([W*0.1,H*0.28,W*0.9,H*0.72],fill=170)
    glow=glow.filter(ImageFilter.GaussianBlur(220))
    tint=Image.new('RGB',(W,H),(34,70,140))
    im=Image.composite(tint,im,glow.point(lambda v:int(v*0.55)))
    # geometric pattern: 8-point stars on a grid, faint gold
    pat=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(pat)
    step=180
    def star(cx,cy,r,col,w=2):
        pts=[]
        for i in range(16):
            rr=r if i%2==0 else r*0.62
            a=math.pi*i/8-math.pi/2
            pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
        d.polygon(pts,outline=col)
    for gy in range(-1,H//step+2):
        for gx in range(-1,W//step+2):
            cx=gx*step+(step//2 if gy%2 else 0); cy=gy*step
            star(cx,cy,step*0.46,(212,175,55,46))
            d.ellipse([cx-4,cy-4,cx+4,cy+4],outline=(212,175,55,60))
    # fade pattern toward the centre so text stays clean
    mask=Image.new('L',(W,H),0); m=ImageDraw.Draw(mask)
    m.ellipse([W*0.05,H*0.30,W*0.95,H*0.70],fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(160))
    a=pat.split()[3]; a=ImageChops.multiply(a,ImageChops.invert(mask).point(lambda v:int(v*0.9)))
    pat.putalpha(a)
    im=im.convert('RGBA'); im.alpha_composite(pat)
    # vignette
    vig=Image.new('L',(W,H),0); v=ImageDraw.Draw(vig); v.rectangle([0,0,W,H],fill=0)
    v.ellipse([-W*0.3,-H*0.15,W*1.3,H*1.15],fill=255); vig=vig.filter(ImageFilter.GaussianBlur(200))
    dark=Image.new('RGBA',(W,H),(0,0,8,255))
    im=Image.composite(im,dark,vig.point(lambda x:int(120+x*0.47)))
    return im.convert('RGB')
def wrap(d,t,f,w):
    out,line=[],''
    for word in t.split():
        if d.textlength((line+' '+word).strip(),font=f)<=w: line=(line+' '+word).strip()
        else: out.append(line); line=word
    return out+[line] if line else out
def gold_text(im,xy,text,font):
    # gold gradient fill with soft shadow
    x,y=xy
    bb=font.getbbox(text); tw,th=bb[2]-bb[0]+20,bb[3]-bb[1]+30
    mask=Image.new('L',(tw,th),0); ImageDraw.Draw(mask).text((10-bb[0],10-bb[1]),text,font=font,fill=255)
    shadow=Image.new('RGBA',(tw,th),(0,0,0,0)); shadow.paste((0,0,0,200),mask=mask.filter(ImageFilter.GaussianBlur(8)))
    im.paste(shadow,(x+4,y+10),shadow)
    grad=Image.new('RGB',(tw,th)); gd=ImageDraw.Draw(grad)
    for i in range(th):
        t=i/th; gd.line([(0,i),(tw,i)],fill=(int(255-30*t),int(240-70*t),int(180-100*t)))
    im.paste(grad,(x,y),mask)
def divider(d,y,col=(212,175,55)):
    cx=W//2
    d.line([(W*0.14,y),(cx-40,y)],fill=col,width=3); d.line([(cx+40,y),(W*0.86,y)],fill=col,width=3)
    pts=[(cx+14*math.cos(math.pi*i/4),y+14*math.sin(math.pi*i/4)) for i in range(8)]
    d.polygon(pts,fill=col)
def make(hook,path,label,sub,layout):
    im=background(); d=ImageDraw.Draw(im)
    hf=F('NotoSerif-Black.ttf',112); lines=wrap(d,hook,hf,int(W*0.84)); lh=int(hf.size*1.28)
    block=lh*len(lines)
    y0=(H-block)//2-40 if layout=='A' else int(H*0.52)
    # top label chip
    lf=F('NotoSerif-Bold.ttf',40); lw=d.textlength(label,font=lf)
    cy=int(H*0.12) if layout=='A' else int(H*0.10)
    d.rounded_rectangle([(W-lw)/2-36,cy-10,(W+lw)/2+36,cy+62],radius=36,outline=(212,175,55),width=3,fill=(10,22,56))
    d.text(((W-lw)/2,cy),label,font=lf,fill=(236,205,110))
    # central emblem for layout B (upper area)
    if layout=='B':
        cx,cyy,r=W//2,int(H*0.30),170
        for k,(rr,wid) in enumerate([(r,4),(r*0.72,2),(r*0.42,2)]):
            pts=[]
            for i in range(16):
                q=rr if i%2==0 else rr*0.62; a=math.pi*i/8-math.pi/2
                pts.append((cx+q*math.cos(a),cyy+q*math.sin(a)))
            d.polygon(pts,outline=(212,175,55),width=wid)
    divider(d,y0-50)
    for i,l in enumerate(lines):
        x=int((W-d.textlength(l,font=hf))/2); gold_text(im,(x,y0+i*lh),l,hf)
    divider(d,y0+block+40)
    sf=F('NotoSerif-Bold.ttf',48)
    for j,l in enumerate(wrap(d,sub,sf,int(W*0.8))):
        d.text(((W-d.textlength(l,font=sf))/2,y0+block+90+j*66),l,font=sf,fill=(240,240,250))
    bf=F('NotoSerif-Black.ttf',46); tag='AHKAM SEEKHO'; tw=d.textlength(tag,font=bf)
    d.rounded_rectangle([(W-tw)/2-40,H-250,(W+tw)/2+40,H-170],radius=14,fill=(212,175,55))
    d.text(((W-tw)/2,H-236),tag,font=bf,fill=(8,16,44))
    im.save(path)
if __name__=='__main__':
    a,b,pre=sys.argv[1:4]
    label=sys.argv[4] if len(sys.argv)>4 else 'SHIA AHKAM'
    sub=sys.argv[5] if len(sys.argv)>5 else 'Hawale ke saath, 1 minute me'
    make(a,pre+'_A.png',label,sub,'A'); make(b,pre+'_B.png',label,sub,'B'); print('ok')

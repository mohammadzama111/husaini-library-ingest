#!/usr/bin/env python3
"""Ahkam Seekho PREMIUM thumbnail series (3 variants), all drawn in code. Pillow + numpy only, no network, no downloaded art.
Usage: thumb_premium.py "HOOK" "Subtitle" "ARABIC (optional)" "LABEL" outprefix
Out: outprefix_1_dome.png, outprefix_2_calligraphy.png, outprefix_3_mihrab.png (1080x1920).
Fonts: Noto Serif / Noto Naskh Arabic / Noto Kufi Arabic (SIL OFL 1.1, free for commercial use)."""
import sys, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
W,H=1080,1920
NOTO='/usr/share/fonts/truetype/noto/'
GOLD=(214,174,60); GOLD_L=(255,236,170)
def F(n,s,**k): return ImageFont.truetype(NOTO+n,s,**k)
def vgrad(top,bot,gamma=1.0):
    t=(np.linspace(0,1,H)**gamma)[:,None,None]
    a=np.array(top)[None,None,:]*(1-t)+np.array(bot)[None,None,:]*t
    return Image.fromarray(np.repeat(a,W,axis=1).astype('uint8'),'RGB')
def glow_layer(draw_fn,color,blur,alpha=1.0):
    m=Image.new('L',(W,H),0); draw_fn(ImageDraw.Draw(m)); m=m.filter(ImageFilter.GaussianBlur(blur))
    m=m.point(lambda v:int(v*alpha)); return Image.new('RGB',(W,H),color),m
def add(im,col,mask): im.paste(col,(0,0),mask)
def stars(im,n,seed,ymax=0.6):
    r=random.Random(seed); d=ImageDraw.Draw(im,'RGBA')
    for _ in range(n):
        x,y=r.randint(0,W),int(r.random()**1.4*H*ymax); s=r.choice([1,1,1,2,2,3]); a=r.randint(120,255)
        d.ellipse([x-s,y-s,x+s,y+s],fill=(255,245,210,a))
        if s==3:
            d.line([x-9,y,x+9,y],fill=(255,245,210,110),width=1); d.line([x,y-9,x,y+9],fill=(255,245,210,110),width=1)
def rays(im,cx,cy,n,spread,color,alpha,seed=3,blur=10):
    r=random.Random(seed); m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
    for i in range(n):
        a=-math.pi/2+(i/(n-1)-0.5)*spread+r.uniform(-.02,.02); w=r.uniform(.012,.035); L=2600
        d.polygon([(cx,cy),(cx+L*math.cos(a-w),cy+L*math.sin(a-w)),(cx+L*math.cos(a+w),cy+L*math.sin(a+w))],fill=r.randint(90,255))
    m=m.filter(ImageFilter.GaussianBlur(blur))
    fall=Image.new('L',(W,H),0); fd=ImageDraw.Draw(fall)
    for y in range(H):
        v=max(0,1-abs(y-cy)/1500); fd.line([(0,y),(W,y)],fill=int(255*v))
    m=ImageChops.multiply(m,fall).point(lambda v:int(v*alpha)); add(im,color,m)
def dome(d,cx,base,rw,rh,fill):
    pts=[(cx-rw,base)]
    for i in range(0,181,6):
        a=math.radians(180-i); pts.append((cx+rw*1.04*math.cos(a)*(1+0.10*math.sin(math.radians(i))),base-rh*math.sin(a)))
    pts.append((cx+rw,base)); d.polygon(pts,fill=fill)
    d.rectangle([cx-3,base-rh-34,cx+3,base-rh+4],fill=fill); d.ellipse([cx-9,base-rh-46,cx+9,base-rh-28],fill=fill)
def crescent(d,cx,cy,r,fill):
    d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=fill)
def minaret(d,cx,base,w,h,fill):
    d.polygon([(cx-w/2,base),(cx-w*0.38,base-h),(cx+w*0.38,base-h),(cx+w/2,base)],fill=fill)
    for k,fr in enumerate((0.55,0.82)):
        y=base-h*fr; d.rectangle([cx-w*0.85,y-8,cx+w*0.85,y+4],fill=fill)
    d.polygon([(cx-w*0.62,base-h),(cx+w*0.62,base-h),(cx,base-h-w*2.2)],fill=fill)
    d.rectangle([cx-2,base-h-w*2.2-30,cx+2,base-h-w*2.2],fill=fill)
def skyline(fill,seed,scale=1.0,base=None,warm=False):
    base=base or int(H*0.80); m=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(m)
    cx=W//2
    dome(d,cx,base-int(130*scale),int(210*scale),int(190*scale),fill)
    for sx in (-1,1):
        dome(d,cx+sx*int(300*scale),base-int(110*scale),int(95*scale),int(95*scale),fill)
        dome(d,cx+sx*int(180*scale),base-int(110*scale),int(60*scale),int(60*scale),fill)
        minaret(d,cx+sx*int(430*scale),base,int(34*scale),int(520*scale),fill)
    d.rectangle([0,base-int(130*scale),W,H],fill=fill)
    d.rectangle([cx-int(260*scale),base-int(150*scale),cx+int(260*scale),base-int(110*scale)],fill=fill)
    # arched windows (warm light)
    if warm:
        r=random.Random(seed)
        for i in range(-5,6):
            x=cx+i*72; y=base-70
            d.rounded_rectangle([x-14,y,x+14,y+62],radius=14,fill=(255,205,100,235))
    return m
def text_block(im,lines,font,cy,gap=1.22,stroke=10,grad=True,glow=True):
    d=ImageDraw.Draw(im); lh=int(font.size*gap); y0=cy-(lh*len(lines))//2
    if glow:
        def gdraw(dd):
            for i,l in enumerate(lines): dd.text((W/2,y0+i*lh+lh*0.8),l,font=font,fill=255,anchor='ms')
        col,m=glow_layer(gdraw,(255,190,70),38,0.9); add(im,col,m)
    for i,l in enumerate(lines):
        y=y0+i*lh+int(lh*0.8)
        d.text((W/2,y),l,font=font,fill=(0,0,0),anchor='ms',stroke_width=stroke,stroke_fill=(10,12,30))
        bb=d.textbbox((W/2,y),l,font=font,anchor='ms'); w,h=bb[2]-bb[0]+8,bb[3]-bb[1]+8
        mask=Image.new('L',(W,H),0); ImageDraw.Draw(mask).text((W/2,y),l,font=font,fill=255,anchor='ms')
        g=Image.new('RGB',(W,H)); gd=ImageDraw.Draw(g)
        for yy in range(bb[1],bb[3]+8):
            t=(yy-bb[1])/max(1,h); gd.line([(0,yy),(W,yy)],fill=(255,int(246-62*t),int(196-120*t)))
        im.paste(g,(0,0),mask)
    return y0,lh
def wrap(f,t,w):
    d=ImageDraw.Draw(Image.new('RGB',(10,10))); out,line=[],''
    for wd in t.split():
        if d.textlength((line+' '+wd).strip(),font=f)<=w: line=(line+' '+wd).strip()
        else: out.append(line); line=wd
    return out+([line] if line else [])
def chip(im,text,y,filled=False):
    d=ImageDraw.Draw(im); f=F('NotoSerif-Bold.ttf',42); w=d.textlength(text,font=f)
    box=[(W-w)/2-44,y,(W+w)/2+44,y+76]
    d.rounded_rectangle(box,radius=38,fill=GOLD if filled else (8,18,48),outline=GOLD,width=3)
    d.text((W/2,y+38),text,font=f,fill=(10,16,40) if filled else GOLD_L,anchor='mm')
def brand(im):
    d=ImageDraw.Draw(im); f=F('NotoSerif-Black.ttf',44); t='AHKAM SEEKHO'; w=d.textlength(t,font=f)
    d.rounded_rectangle([(W-w)/2-42,H-200,(W+w)/2+42,H-120],radius=14,fill=GOLD)
    d.text((W/2,H-160),t,font=f,fill=(8,16,44),anchor='mm')
def sub(im,s,y):
    d=ImageDraw.Draw(im); f=F('NotoSerif-Bold.ttf',50)
    for i,l in enumerate(wrap(f,s,int(W*0.82))):
        d.text((W/2,y+i*68),l,font=f,fill=(240,242,255),anchor='mt',stroke_width=4,stroke_fill=(5,8,24))
def finish(im):
    # vignette + subtle grain for a filmic look
    v=Image.new('L',(W,H),255); ImageDraw.Draw(v).ellipse([-W*0.35,-H*0.12,W*1.35,H*1.12],fill=0)
    v=v.filter(ImageFilter.GaussianBlur(210)).point(lambda x:int(x*0.55))
    im.paste((0,0,6),(0,0),v)
    a=np.asarray(im).astype('int16'); rng=np.random.default_rng(5); a+=rng.normal(0,3.2,a.shape).astype('int16')[:,:,:1]
    return Image.fromarray(np.clip(a,0,255).astype('uint8'),'RGB')
# ---------- variants ----------
def v1_dome(hook,subt,ar,label):
    im=vgrad((4,8,26),(24,52,110),1.6); stars(im,230,1)
    # moon glow + crescent
    col,m=glow_layer(lambda d:d.ellipse([W*0.62,H*0.08,W*0.62+260,H*0.08+260],fill=255),(120,160,255),120,.55); add(im,col,m)
    mx,my=int(W*0.62)+130,int(H*0.08)+130
    cm=Image.new('L',(W,H),0); cd=ImageDraw.Draw(cm); cd.ellipse([mx-64,my-64,mx+64,my+64],fill=255); cd.ellipse([mx-64+34,my-64-10,mx+64+34,my+64-10],fill=0)
    im.paste((255,244,205),(0,0),cm); d=ImageDraw.Draw(im)
    base=int(H*0.80); cx=W//2
    rays(im,cx,base-300,17,2.0,(255,214,120),0.6)
    col,m=glow_layer(lambda dd:dd.ellipse([cx-300,base-520,cx+300,base+60],fill=255),(255,170,60),130,.6); add(im,col,m)
    far=skyline((18,36,80,255),2,0.80,base-60).filter(ImageFilter.GaussianBlur(2)); im.paste(far,(0,0),far)
    haze=vgrad((0,0,0),(40,70,130),1)  # low mist
    mm=Image.new('L',(W,H),0); ImageDraw.Draw(mm).rectangle([0,base-260,W,base+80],fill=120); mm=mm.filter(ImageFilter.GaussianBlur(70)); im.paste(haze,(0,0),mm)
    near=skyline((3,6,18,255),3,1.0,base,warm=True); im.paste(near,(0,0),near)
    chip(im,label,int(H*0.075),True)
    f=F('NotoSerif-Black.ttf',128); lines=wrap(f,hook,int(W*0.86)); text_block(im,lines,f,int(H*0.33),stroke=12)
    sub(im,subt,int(H*0.33)+ (len(lines)*int(128*1.22))//2+40)
    brand(im); return finish(im)
def v2_cal(hook,subt,ar,label):
    im=vgrad((6,6,22),(30,20,60),1.2); stars(im,160,2,.5)
    # mandala rings behind
    cx,cy=W//2,int(H*0.42)
    def ring(d):
        for r,wd in ((470,5),(420,3),(330,3),(240,3)):
            d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=255,width=wd)
        for i in range(24):
            a=math.pi*2*i/24; d.line([cx+250*math.cos(a),cy+250*math.sin(a),cx+470*math.cos(a),cy+470*math.sin(a)],fill=255,width=2)
        for k in range(16):
            a=math.pi*2*k/16; p=[(cx+330*math.cos(a+dd),cy+330*math.sin(a+dd)) for dd in (-0.09,0,0.09)]
            d.polygon([(cx+420*math.cos(a),cy+420*math.sin(a)),p[0],p[2]],outline=255,width=2)
    col,m=glow_layer(ring,(255,200,90),3,0.9); add(im,col,m)
    col,m=glow_layer(ring,(255,170,60),24,0.8); add(im,col,m)
    col,m=glow_layer(lambda d:d.ellipse([cx-420,cy-420,cx+420,cy+420],fill=255),(90,60,170),160,.55); add(im,col,m)
    rays(im,cx,cy,13,2.6,(255,205,120),0.35,seed=7,blur=14)
    # giant Arabic calligraphy
    if ar:
        af=F('NotoNaskhArabic-Bold.ttf',230)
        def adraw(dd): dd.text((W/2,cy-40),ar,font=af,fill=255,anchor='mm',features=['-liga'] if False else None)
        col,m=glow_layer(adraw,(255,190,70),30,1.0); add(im,col,m)
        mk=Image.new('L',(W,H),0); ImageDraw.Draw(mk).text((W/2,cy-40),ar,font=af,fill=255,anchor='mm')
        g=Image.new('RGB',(W,H)); gd=ImageDraw.Draw(g)
        for y in range(H):
            t=min(1,max(0,(y-(cy-200))/400)); gd.line([(0,y),(W,y)],fill=(255,int(244-70*t),int(190-110*t)))
        im.paste(g,(0,0),mk)
    chip(im,label,int(H*0.075),False)
    f=F('NotoSerif-Black.ttf',120); lines=wrap(f,hook,int(W*0.86)); y0,lh=text_block(im,lines,f,int(H*0.70),stroke=12)
    sub(im,subt,y0+lh*len(lines)+30)
    brand(im); return finish(im)
def v3_mihrab(hook,subt,ar,label):
    im=vgrad((10,10,30),(18,40,86),1.3); stars(im,120,3,.4)
    cx=W//2
    def arch(d,x0,x1,top,bot,fill=255,width=0,outline=None):
        r=(x1-x0)/2; pts=[(x0,bot),(x0,top+r)]
        for i in range(0,181,4):
            a=math.radians(180-i); pts.append((cx+r*math.cos(a)*1.0, top+r-r*1.25*math.sin(a)))
        pts+= [(x1,top+r),(x1,bot)]
        d.polygon(pts,fill=fill) if width==0 else d.line(pts+[pts[0]],fill=outline,width=width)
    # outer frame layers (depth)
    for i,(inset,colr) in enumerate(((0,(212,174,60)),(26,(10,14,36)),(44,(150,118,38)),(70,(8,14,40)))):
        d=ImageDraw.Draw(im); arch(d,90+inset,W-90-inset,170+inset,H-230,fill=colr)
    # inner glow
    col,m=glow_layer(lambda dd:dd.ellipse([cx-330,H*0.30,cx+330,H*0.62],fill=255),(255,190,80),110,.8); add(im,col,m)
    rays(im,cx,int(H*0.40),11,1.6,(255,214,130),0.30,seed=9,blur=12)
    d=ImageDraw.Draw(im)
    # hanging lantern
    d.line([cx,250,cx,330],fill=GOLD,width=4)
    col,m=glow_layer(lambda dd:dd.ellipse([cx-60,320,cx+60,440],fill=255),(255,180,60),40,1.0); add(im,col,m)
    d.polygon([(cx-26,340),(cx+26,340),(cx+44,400),(cx,436),(cx-44,400)],fill=(255,214,120),outline=GOLD)
    d.polygon([(cx-34,340),(cx+34,340),(cx,310)],fill=GOLD)
    chip(im,label,490,True)
    f=F('NotoSerif-Black.ttf',112); lines=wrap(f,hook,int(W*0.68)); y0,lh=text_block(im,lines,f,int(H*0.57),stroke=11)
    sub(im,subt,y0+lh*len(lines)+10) if False else None
    d=ImageDraw.Draw(im); sf=F('NotoSerif-Bold.ttf',40)
    for i,l in enumerate(wrap(sf,subt,int(W*0.72))):
        d.text((W/2,y0+lh*len(lines)+30+i*62),l,font=sf,fill=(240,242,255),anchor='mt',stroke_width=4,stroke_fill=(5,8,24))
    brand(im); return finish(im)
if __name__=='__main__':
    hook,subt,ar,label,pre=sys.argv[1:6]
    v1_dome(hook,subt,ar,label).save(pre+'_1_dome.png'); v2_cal(hook,subt,ar,label).save(pre+'_2_calligraphy.png'); v3_mihrab(hook,subt,ar,label).save(pre+'_3_mihrab.png'); print('ok')

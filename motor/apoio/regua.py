"""recortes com régua: regua2.py saida.jpg nome:x0,y0,x1,y1:passo:escala ...   (pontos da pintura; escala = ampliação)"""
import sys
from PIL import Image,ImageDraw
Image.MAX_IMAGE_PIXELS=None; L=[]
for a in sys.argv[2:]:
    n,b,p,k=a.split(':'); b=[int(v) for v in b.split(',')]; p=int(p); k=float(k); i=Image.open(f'quadros/{n}.png').convert('RGB'); b=[max(0,b[0]),max(0,b[1]),min(i.width,b[2]),min(i.height,b[3])]; i=i.crop(b); i=i.resize((round(i.width*k),round(i.height*k)),Image.LANCZOS); d=ImageDraw.Draw(i)
    for x in range((b[0]//p+1)*p,b[2],p): d.line([((x-b[0])*k,0),((x-b[0])*k,i.height)],fill=(255,255,0) if x%(5*p)==0 else (110,220,110)); d.text(((x-b[0])*k+2,1),str(x),fill=(255,255,255),stroke_width=1,stroke_fill=(0,0,0))
    for y in range((b[1]//p+1)*p,b[3],p): d.line([(0,(y-b[1])*k),(i.width,(y-b[1])*k)],fill=(255,255,0) if y%(5*p)==0 else (110,220,110)); d.text((1,(y-b[1])*k+1),str(y),fill=(255,255,255),stroke_width=1,stroke_fill=(0,0,0))
    d.text((40,16),n,fill=(255,80,80),stroke_width=2,stroke_fill=(0,0,0)); L.append(i)
W=1950; x=y=h=0; T=Image.new('RGB',(W,9000))
for i in L:
    if x+i.width>W and x: x=0; y+=h+6; h=0
    T.paste(i,(x,y)); x+=i.width+6; h=max(h,i.height)
T.crop((0,0,W,y+h)).save(sys.argv[1],quality=87); print(W,y+h)

# splits "full render minus base render" into one transparent cut-out per device
import io,base64
from PIL import Image,ImageChops,ImageFilter,ImageDraw
def uri(im,q):
    b=io.BytesIO();im.save(b,'WEBP',quality=q,method=4);return 'data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode(),len(b.getvalue())
def region(name,size):
    m=Image.new('L',size,0);d=ImageDraw.Draw(m);line=lambda x:549-(x-807)*.165
    if name=='car':d.rectangle((120,300,335,520),fill=255)
    if name=='wb':d.rectangle((345,360,395,425),fill=255)
    if name=='hp':d.polygon([(850,300),(1060,300),(1060,line(1060)),(850,line(850))],fill=255)
    if name=='bat':d.polygon([(700,440),(849,440),(849,line(849)+1),(1060,line(1060)+1),(1060,680),(700,680)],fill=255)
    if name=='fbat':d.rectangle((560,350,690,520),fill=255)
    return m
def split(full,base,names):
    a=Image.open(full).convert('RGBA');b=Image.open(base).convert('RGBA');g=Image.new('RGBA',a.size,(120,120,120,255))
    d=ImageChops.difference(Image.alpha_composite(g,a).convert('RGB'),Image.alpha_composite(g,b).convert('RGB'));r=d.split();d=ImageChops.lighter(ImageChops.lighter(r[0],r[1]),r[2])
    d=d.filter(ImageFilter.MedianFilter(3)).point(lambda v:min(255,max(0,v-2)*40)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    out={};n=0
    for k in names:
        m=ImageChops.multiply(d,region(k,a.size));m=ImageChops.multiply(m,a.getchannel('A'));bb=m.point(lambda v:255 if v>8 else 0).getbbox();l=a.copy();l.putalpha(m);l=l.crop(bb)
        u,z=uri(l,86);n+=z;out['bat' if k=='fbat' else k]=[u,*(round(v/a.size[0],5) for v in(bb[0],bb[1],bb[2]-bb[0],bb[3]-bb[1]))]
    u,z=uri(b,84);return u,out,z,n

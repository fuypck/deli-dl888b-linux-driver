from PIL import Image, ImageDraw
from pathlib import Path
img = Image.new('1', (480, 320), 1)
d = ImageDraw.Draw(img)
for i in range(10):
    d.line((20,20+i*4,200,20+i*4), fill=0, width=1)
    d.line((240+i*4,20,240+i*4,100), fill=0, width=1)
d.rectangle((20,130,99,149), fill=0)
for y in range(40):
    for x in range(80):
        if (x//2+y//2)%2 == 0:
            img.putpixel((140+x,130+y),0)
header = ('SIZE 60 mm, 40 mm\r\nGAP 3 mm, 0 mm\r\n'
          'DIRECTION 0,0\r\nREFERENCE 0,0\r\nOFFSET 0 mm\r\n'
          'CLS\r\nBITMAP 0,0,60,320,1,').encode('ascii')
Path('/tmp/deli-tspl-test.prn').write_bytes(header + img.tobytes() + b'\r\nPRINT 1,1\r\n')
img.save('/tmp/deli-tspl-preview.png')

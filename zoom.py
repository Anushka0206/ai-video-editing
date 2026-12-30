import sys, os
from PIL import Image
src = sys.argv[1]; out = sys.argv[2]
os.makedirs(out, exist_ok=True)
for name in sys.argv[3:]:
    im = Image.open(os.path.join(src, name + '.jpg'))
    W, H = im.size
    fw, fh = W // 6, H // 2
    k = 0
    for r in range(2):
        for c in range(2):
            box = (c * 3 * fw, r * fh, (c * 3 + 3) * fw, (r + 1) * fh)
            crop = im.crop(box)
            if crop.getextrema() and max(e[1] for e in crop.getextrema()) < 12:
                continue
            crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
            k += 1
            crop.save(os.path.join(out, f'{name}_z{r*2+c+1}.jpg'), quality=92)
    print(name, im.size, k)

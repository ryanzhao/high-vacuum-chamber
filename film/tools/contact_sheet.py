import sys
from PIL import Image
fs=[int(x) for x in sys.argv[2].split(',')]; W,H=960,540; s=Image.new('RGB',(W*2,H*((len(fs)+1)//2)))
for i,f in enumerate(fs): s.paste(Image.open(f'work/chamber_dark2/comp_take_b/f{f:04d}.png').convert('RGB').resize((W,H)),((i%2)*W,(i//2)*H))
s.save(f'work/chamber_dark2/{sys.argv[1]}.jpg',quality=90)

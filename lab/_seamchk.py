import sys
sys.stdout.reconfigure(encoding="utf-8")
from PIL import Image
import numpy as np
a=np.asarray(Image.open("lab/_shots/_crag2_tiled.png").convert("RGB")).astype(int)
N=512
seam_v=np.abs(a[:,N-1].astype(int)-a[:,N].astype(int)).mean()
seam_h=np.abs(a[N-1,:].astype(int)-a[N,:].astype(int)).mean()
print("seam mean diff vertical=%.2f horizontal=%.2f"%(_v if False else seam_v,seam_h))

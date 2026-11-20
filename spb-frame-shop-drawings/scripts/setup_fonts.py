"""Copy the drawing fonts where cairosvg and the PDF writer find them (~/.fonts), once per computer.
osifont (the CAD lettering), Architects Daughter ('hand' lettering), Newsreader and Hanken Grotesk (titles, notes)."""
import os, shutil, subprocess, glob
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dst = os.path.expanduser('~/.fonts'); os.makedirs(dst, exist_ok=True)
for f in glob.glob(here + '/assets/fonts/*.ttf') + glob.glob(here + '/eng/assets/fonts/*.ttf'):
    shutil.copy(f, dst)
try: subprocess.run(['fc-cache', '-f', dst], check=False, capture_output=True)
except FileNotFoundError: pass
print('fonts in', dst, sorted(os.listdir(dst)))

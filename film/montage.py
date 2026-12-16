from pathlib import Path
from score import captions
import subprocess as sp
from music import soundtrack
repo=Path(__file__).resolve().parent
targets=[Path('preview')/l/'film.mp4' for l in ['','en']]
captions(repo/'texte.txt',[5]*23,targets)
for l,target in zip(['fr','en'],targets):
 movie=next(Path('film-'+l).rglob('Metro.mp4'))
 soundtrack(movie,target,115)
 sp.run(['ffmpeg','-v','error','-y','-ss','7','-i',movie,'-frames:v','1','-quality','90',target.with_name('nice.webp')],check=True)

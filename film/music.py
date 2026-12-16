"""Bande musicale du film métropolitain."""
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
RECORDING = HERE / 'gymnopedie-1.ogg'
CREDIT = 'Erik Satie — Gymnopédie nº 1 · Robin Alciatore, piano · Musopen'
START = {115: 0}


def soundtrack(movie, out, length, cache=None):
    """Reuse the same stereo master in the French and English editions."""
    out = Path(out)
    with TemporaryDirectory(dir=out.parent) as tmp:
        tmp = Path(tmp)
        piano = (cache or tmp) / f'satie-{length:g}.m4a'
        if not piano.exists():
            filters = (f'atrim=start={START[length]}:duration={length},asetpts=PTS-STARTPTS,'
                       'loudnorm=I=-26:TP=-4:LRA=8,aresample=48000,'
                       f'afade=t=in:d=0.25,afade=t=out:st={length-2.2}:d=2.2:curve=hsin')
            sp.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', RECORDING, '-af', filters,
                    '-c:a', 'aac', '-b:a', '160k', piano], check=True)
        result = tmp / 'scored.mp4'
        sp.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', movie, '-i', piano,
                '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy',
                '-metadata', 'comment=' + CREDIT, '-movflags', '+faststart', result], check=True)
        result.replace(out)

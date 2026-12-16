"""Sous-titres français et anglais pour le film Manim."""
from pathlib import Path

def captions(script,slots,targets):
    lines=Path(script).read_text().splitlines()
    assert len(lines)==2*len(slots)
    def stamp(t):return f'00:{int(t//60):02d}:{t%60:06.3f}'
    for i,lang in enumerate(('fr','en')):
        elapsed=0
        vtt='WEBVTT\n\n'
        for j,(s,line) in enumerate(zip(slots,lines[i::2])):
            phrase=line.replace('|','\n')
            vtt+=f'{j+1}\n{stamp(elapsed+.05)} --> {stamp(elapsed+s-.08)}\n{phrase}\n\n'
            elapsed+=s
        for target in targets:target.with_suffix('.'+lang+'.vtt').write_text(vtt.rstrip()+'\n')

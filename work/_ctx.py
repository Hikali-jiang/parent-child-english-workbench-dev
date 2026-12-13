import pathlib
import sys

NAMES = ['会臭的', '都洗掉', '的背不好', '它调正过来', '转木马吧',
         '你在这呢！', '车来往。我们必须要小心', '真脏，抬起下巴，我给你搓搓']

for p in sorted(pathlib.Path('disk').glob('*.txt')):
    lines = [l.strip() for l in p.read_text(encoding='utf-8').split('\n')]
    lines = [l for l in lines if l]
    for i, ln in enumerate(lines):
        if ln in NAMES:
            print(f'=== [{p.stem}] {ln!r} @ {i}')
            for j in range(max(0, i - 2), min(len(lines), i + 2)):
                print(('  >>' if j == i else '    '), j, repr(lines[j][:78]))

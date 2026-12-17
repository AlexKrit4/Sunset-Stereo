from pathlib import Path
from hashlib import sha256

original = Path('/opt/sunset-stereo')
redesign = Path('/opt/sunset-stereo-redesign')
checked = 0
for directory in ['assets', 'vps']:
    for source in (original / directory).iterdir():
        if not source.is_file():
            continue
        target = redesign / directory / source.name
        assert target.is_file(), f'Missing {target}'
        assert sha256(source.read_bytes()).digest() == sha256(target.read_bytes()).digest(), f'Changed engine data: {source.name}'
        checked += 1
assert ':1337' not in (redesign / 'design/lounge.js').read_text()
assert 'fetch(' not in (redesign / 'design/lounge.js').read_text()
print(f'PASS: {checked} engine, asset and book-pool files are byte-identical. Presentation layer makes no network/API calls.')

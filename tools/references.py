from urllib.request import Request, urlopen
from pathlib import Path

references = {
    'bonus-award.webp': 'https://www.casinozca.com/storage/thumbs/games/le-bandit-hacksaw-gaming-185762-ca_1000-600.webp',
    'bonus-result.webp': 'https://www.casinozca.com/storage/thumbs/games/le-bandit-hacksaw-gaming-185765-ca_1000-600.webp',
}
for name, url in references.items():
    target = Path('/opt/sunset-stereo-redesign/tools') / ('provider-' + name)
    target.write_bytes(urlopen(Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=20).read())
    print(target)

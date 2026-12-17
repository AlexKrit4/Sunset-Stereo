from pathlib import Path
import shutil
import jsbeautifier

source = Path('/opt/sunset-stereo')
target = Path('/opt/sunset-stereo-redesign')
for name in ['assets', 'vps']:
    shutil.copytree(source / name, target / name, dirs_exist_ok=True)
for name in ['index.html', 'sunset-scene.jpg', 'big-fathers-logo.png', 'big-fathers-mark.png']:
    shutil.copy2(source / name, target / name)
analysis = target / 'tools' / 'analysis'
analysis.mkdir(exist_ok=True)
(analysis / 'game.js').write_text(jsbeautifier.beautify((source / 'assets/index-DQrRNuYz.js').read_text()))
(analysis / 'game.css').write_text((source / 'assets/index-DXDcuxwW.css').read_text().replace('}', '}\n'))
print('Independent build copied. Original files unchanged.')

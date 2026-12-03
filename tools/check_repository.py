#!/usr/bin/env python3
"""Check the packaged sketches, project-local KiCad symbols, links and hashes."""
from pathlib import Path
import csv
import hashlib
import re
import struct
import urllib.parse
import zipfile

ROOT=Path(__file__).resolve().parents[1]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

sketches=sorted(ROOT.rglob('*.ino'))
assert len(sketches)==4
for sketch in sketches:
    assert sketch.stem==sketch.parent.name, sketch
    assert len(list(sketch.parent.glob('*.ino')))==1, sketch

projects=sorted(ROOT.rglob('*.kicad_pro'))
assert len(projects)==4
for project in projects:
    assert project.with_suffix('.kicad_sch').is_file(), project
    assert (project.parent/'BBM.kicad_sym').is_file(), project
    assert '${KIPRJMOD}/BBM.kicad_sym' in (project.parent/'sym-lib-table').read_text(), project

for pdf in ROOT.rglob('*.pdf'):
    data=pdf.read_bytes()
    assert data.startswith(b'%PDF-') and b'%%EOF' in data[-2048:], pdf

for archive in ROOT.rglob('*.zip'):
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None, archive

for uf2 in ROOT.rglob('*.uf2'):
    data=uf2.read_bytes()
    assert len(data)%512==0, uf2
    for offset in range(0,len(data),512):
        a,b=struct.unpack_from('<II',data,offset)
        end=struct.unpack_from('<I',data,offset+508)[0]
        assert (a,b,end)==(0x0A324655,0x9E5D5157,0x0AB16F30), uf2

# Check new navigation documents. Original historical text remains unchanged.
docs=[ROOT/'README.md',ROOT/'docs/ARDUINO_IDE.md',ROOT/'docs/VERSIONS.md',
      ROOT/'docs/KNOWN_ISSUES.md',ROOT/'docs/inventory/README.md']
for doc in docs:
    for link in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
        if urllib.parse.urlparse(link).scheme or link.startswith('#'):
            continue
        target=doc.parent/urllib.parse.unquote(link.split('#',1)[0])
        assert target.exists(), (doc,link)

with (ROOT/'docs/inventory/SOURCE_INVENTORY.csv').open(encoding='utf-8-sig',newline='') as f:
    rows=list(csv.DictReader(f))
for row in rows:
    if row['status']=='included':
        p=ROOT/row['repository_path']
        assert p.stat().st_size==int(row['original_bytes']), p
        assert sha(p)==row['sha256'], p

index=ROOT/'docs/inventory/ASSET_INDEX.csv'
if index.exists():
    with index.open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            p=ROOT/row['path']
            assert p.stat().st_size==int(row['bytes']) and sha(p)==row['sha256'], p

print(f'PASS: {len(sketches)} Arduino sketch folders, {len(projects)} KiCad projects, '
      f'{sum(r["status"]=="included" for r in rows)} preserved originals; '
      f'{sum(r["status"]=="unavailable" for r in rows)} explicitly unavailable originals.')

"""Validate the static tour and compare it with the deployable archive. Python 3.9+."""
import hashlib
import json
from pathlib import Path
import struct
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
BUNDLE = ROOT / 'dist/3d-web-house-tour.zip'


def require(condition, message):
    if not condition:
        raise SystemExit('FAIL: ' + str(message))


def main():
    files = {f.relative_to(SITE).as_posix(): f for f in SITE.rglob('*')
             if f.is_file() and not any(part.startswith('.') for part in f.relative_to(SITE).parts)}
    with ZipFile(BUNDLE) as z:
        names = z.namelist()
        require(len(names) == len(files) and set(names) == set(files), 'archive file list differs from site/')
        for key in names:
            require(z.read(key) == files[key].read_bytes(), 'archive differs at ' + key)
    for name in ['index.html', 'app.js', 'world.js', 'nav.js', 'style.css', 'benchmark.js',
                 'vendor/three.module.min.js', 'vendor/libs/basis/basis_transcoder.wasm',
                 'vendor/libs/meshopt_decoder.module.js']:
        require(name in files, name)
    locations = json.loads(files['assets/points.json'].read_bytes())
    require(len(locations) == 12, 'expected 12 locations')
    for key in locations:
        require('assets/preview/' + key + '.webp' in files, key)
    digests = set()
    for mode in ('am', 'day', 'gold', 'night'):
        light = files[f'assets/light/{mode}.ktx2'].read_bytes()
        require(light[:12] == b'\xabKTX 20\xbb\r\n\x1a\n', mode)
        require(struct.unpack_from('<II', light, 20) == (3072, 3072), mode)
        require(f'assets/light/{mode}.webp' in files, mode)
        for key in locations:
            image = files[f'assets/pano/{mode}-{key}.webp'].read_bytes()
            digests.add(hashlib.sha256(image).digest())
        for key in ('living', 'front', 'bath', 'hall'):
            require(f'assets/pano/{mode}-{key}-env.webp' in files, key)
    require(len(digests) == 48, 'missing or repeated panoramas')
    for name, file in files.items():
        if name.endswith('.webp'):
            header = file.read_bytes()[:12]
            require(header[:4] == b'RIFF' and header[8:] == b'WEBP', name)
    models = json.loads(files['assets/models/manifest.json'].read_bytes())
    require(len(models) == 12, 'expected 12 GLBs')
    triangles = 0
    for group, row in models.items():
        data = files[f'assets/models/{group}.glb'].read_bytes()
        require(struct.unpack_from('<4sII', data) == (b'glTF', 2, len(data)), group)
        require(len(data) == row['bytes'], group)
        length = struct.unpack_from('<I', data, 12)[0]
        doc = json.loads(data[20:20+length])
        require('EXT_meshopt_compression' in doc['extensionsUsed'], group)
        require(all('uri' not in b for b in doc['buffers']), group)
        count = 0
        for node in doc['nodes']:
            if 'mesh' not in node:
                continue
            attrs = node.get('extensions', {}).get('EXT_mesh_gpu_instancing', {}).get('attributes')
            copies = doc['accessors'][next(iter(attrs.values()))]['count'] if attrs else 1
            for part in doc['meshes'][node['mesh']]['primitives']:
                count += copies * (doc['accessors'][part['indices']]['count'] // 3)
        require(count == row['tri'], group)
        triangles += count
    print(f'PASS: {len(files)} site files match ZIP, {triangles} triangles, 48 panoramas, 4 lights')
    print('ZIP SHA-256:', hashlib.sha256(BUNDLE.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()

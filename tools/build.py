"""Build LilyRuntime-SpineHD from EL Steam 8834157 using retoc 0.1.5."""
import argparse
import hashlib
import json
import shutil
import struct
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'LilyRuntime_SpineHD_0_P'
INPUTS = {
    'global.utoc': '4ba3ccf3e48d9556c3ab548cd81b88a105ab72534b007b05a2e5aeefa2987f46',
    'global.ucas': '91ecd6bd5c1b11a3a1658ebddf2356841e15ea0c016ebdfb5a4120c74e865a49',
    'EnderLilies-WindowsNoEditor.utoc': '6286563bcee308bd8efffa56fdd712f7d75746d79c4240c1d326d62d617821d8',
    'EnderLilies-WindowsNoEditor.ucas': '2fc0f3b83797824ed4d0474d06388d5e9d26ac9d9c3434197f62896bc3925a6b',
}


def check(test, message):
    if not test:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as fh:
        return hashlib.file_digest(fh, 'sha256').hexdigest()


def pages():
    data = json.loads((ROOT/'data/pages.json').read_text(encoding='utf8'))
    rows = data['entries']
    check(data['el_steam_build'] == '8834157', 'Unsupported game build')
    check(len(rows) == len({name(r) for r in rows}) == 34, 'Invalid page set')
    for r in rows:
        factor = {'keep': 1, 'waifu2x_2x': 2}[r['action']]
        check([s*factor for s in r['png']] == r['atlas_size'], name(r))
    check(sum(r['action'] == 'waifu2x_2x' for r in rows) == 28, 'Expected 28 upgrades')
    return rows


def name(r):
    return r['texture'].split('.')[1]


def relative(r):
    return r['texture'].split('.')[0].replace('/Game/', 'EnderLilies/Content/')+'.uasset'


def extract(retoc, src, dest, rows, filtered):
    cmd = [retoc, 'to-legacy', src, dest, '--version', 'UE4_26', '--no-shaders', '--no-parallel']
    paths = {relative(r) for r in rows}
    if filtered:
        for path in sorted(paths):
            cmd.extend(['-f', path])
    subprocess.run(cmd, check=True)
    actual = {p.relative_to(dest).as_posix() for p in dest.rglob('*') if p.is_file()}
    check(actual == paths | {p[:-7]+'.uexp' for p in paths}, 'Unexpected legacy file set')


def inspect(asset, r, size):
    """Validate the one-export, one-inline-mip layout before reading any pixels."""
    a = bytearray(asset.read_bytes())
    e = bytearray(asset.with_suffix('.uexp').read_bytes())
    w, h = size
    count = w*h
    off = len(e)-28-count
    pkg = r['texture'].split('.')[0].encode()
    n, = struct.unpack_from('<I', a, 28)
    check(a[:4] == e[-4:] == bytes.fromhex('c1832a9e'), asset)
    check(a[32:32+n] == pkg+b'\0' and struct.unpack_from('<I', a, 24)[0] == len(a), asset)
    check(struct.unpack_from('<II', e, 49) == tuple(r['atlas_size']), f'ImportedSize {asset}')
    check(struct.unpack_from('<qq', a, len(a)-92) == (len(e)-4, len(a)), f'export {asset}')
    check(struct.unpack_from('<q', a, n+164)[0] == len(a)+len(e)-4, f'bulk {asset}')
    tag = struct.pack('<4I8s6I', w, h, 1, 8, b'PF_DXT5', 0, 1, 1, 72, count, count)
    check(off == 255 and e[off-56:off-8] == tag, f'layout {asset} offset={off}')
    check(struct.unpack_from('<3I', e, len(e)-28) == (w, h, 1), f'mip {asset}')
    return a, e, off, n


def dds_header(w, h):
    fields = [124, 0x81007, h, w, w*h, 0, 1]+[0]*11+[32, 4, 0x35545844]+[0]*5+[4096, 0, 0, 0, 0]
    return b'DDS '+struct.pack('<31I', *fields)


def bc3(dds, w, h):
    b = dds.read_bytes()
    check(len(b) == 128+w*h and b[:4] == b'DDS ', dds)
    head = struct.unpack_from('<31I', b, 4)
    check(head[0] == 124 and head[2:4] == (h, w) and head[5] <= 1 and head[6] <= 1
          and head[18] == 32 and head[19] & 4 and b[84:88] == b'DXT5' and head[27] == 0, dds)
    return b[128:]


def replace(src, dest, r, pixels):
    a, e, off, n = inspect(src, r, r['png'])
    w, h = r['atlas_size']
    check(len(pixels) == w*h, 'Invalid BC3 length')
    e[off:-28] = pixels
    struct.pack_into('<II', e, off-56, w, h)
    struct.pack_into('<II', e, off-16, len(pixels), len(pixels))
    struct.pack_into('<II', e, len(e)-28, w, h)
    # Recompute the end of platform data and start of inline bulk payload.
    struct.pack_into('<q', e, off-64, len(a)+len(e)-12)
    struct.pack_into('<q', e, off-8, len(a)+off)
    struct.pack_into('<q', a, len(a)-92, len(e)-4)
    struct.pack_into('<q', a, n+164, len(a)+len(e)-4)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(a)
    dest.with_suffix('.uexp').write_bytes(e)


def images(args, job, rows):
    for directory in ('source', 'rgb', 'scaled', 'hd', 'dds'):
        (job/directory).mkdir()
    for r in rows:
        _, e, off, _ = inspect(job/'original'/relative(r), r, r['png'])
        if r['action'] == 'keep':
            continue
        stem = name(r)
        src = job/'source'/(stem+'.dds')
        src.write_bytes(dds_header(*r['png'])+e[off:-28])
        ff = [args.ffmpeg, '-nostdin', '-v', 'error', '-i', src]
        subprocess.run(ff+['-pix_fmt', 'rgb24', job/'rgb'/(stem+'.png')], check=True)
    model = args.waifu.parent/'models-cunet'
    with (job/'waifu2x.log').open('wb') as log:
        subprocess.run([args.waifu, '-i', job/'rgb', '-o', job/'scaled', '-s', '2',
                        '-n', '-1', '-t', '256', '-m', model, '-f', 'png'],
                       check=True, stdout=log, stderr=subprocess.STDOUT)
    for r in rows:
        if r['action'] == 'keep':
            continue
        stem = name(r)
        png = stem+'.png'
        src = job/'source'/(stem+'.dds')
        check((job/'scaled'/png).is_file(), f'Missing waifu2x output: {png}')
        # Straight RGB only through CUnet. Resample the source alpha independently.
        graph = ('[0:v]format=rgba,alphaextract,scale=iw*2:ih*2:flags=bicubic'
                 ':param0=0:param1=0.5[a];[1:v]format=rgb24[rgb];[rgb][a]alphamerge,format=rgba')
        subprocess.run([args.ffmpeg, '-nostdin', '-v', 'error', '-i', src, '-i', job/'scaled'/png,
                        '-filter_complex', graph, '-frames:v', '1', job/'hd'/png], check=True)
        subprocess.run([args.texconv, '-nologo', '--ignore-srgb', '-f', 'BC3_UNORM',
                        '-m', '1', '-dx9', '-o', job/'dds', job/'hd'/png], check=True)
        pixels = bc3(job/'dds'/(stem+'.dds'), *r['atlas_size'])
        replace(job/'original'/relative(r), job/'edit'/relative(r), r, pixels)


def atlas_pages(asset):
    """Read the cooked atlasPages imports and rawData FString for the pinned release."""
    import re
    header = asset.read_bytes()
    export = asset.with_suffix('.uexp').read_bytes()

    def number(data, offset):
        return struct.unpack_from('<i', data, offset)[0]

    def string(data, offset):
        units = number(data, offset)
        size = units if units >= 0 else -2*units
        stop = offset+4+size
        text = data[offset+4:stop].decode('utf8' if units >= 0 else 'utf-16-le')
        check(text.endswith('\0'), 'Invalid FString')
        return text[:-1], stop

    _, summary = string(header, 28)
    names = []
    cursor = number(header, summary+8)
    for _ in range(number(header, summary+4)):
        label, end = string(header, cursor)
        names.append(label)
        cursor = end+4  # serialized name hashes
    imports = number(header, summary+32)
    count = number(header, summary+28)

    def resolve(ref):
        check(-count <= ref < 0, 'Expected imported object')
        i = imports+28*(-ref-1)
        return names[number(header, i+8)], number(header, i+16), names[number(header, i+20)]

    check(names[number(export, 0)] == 'atlasPages', asset)
    pages = number(export, 33)
    offset = 37+pages*4
    check(names[number(export, offset)] == 'rawData', asset)
    raw, _ = string(export, offset+25)
    matches = re.findall(r'(?m)^(.+?\.png)\r?\nsize:\s*(\d+),\s*(\d+)', raw)
    check(len(matches) == pages, asset)
    for i, (label, w, h) in enumerate(matches):
        kind, outer, obj = resolve(number(export, 37+4*i))
        parent, _, pkg = resolve(outer)
        check(kind == 'Texture2D' and parent == 'Package', asset)
        yield (i+1, label, [int(w), int(h)], pkg+'.'+obj)


def audit_atlas(retoc, job, rows):
    groups = {}
    for r in rows:
        package = r['atlas'].split('.')[0]
        groups.setdefault(package, []).append((r['page_index'], r['page'], r['atlas_size'], r['texture']))
    check(len(groups) == 33, 'Expected 33 atlas assets')
    out = job/'atlas'
    extract(retoc, job/'stock', out, [{'texture': p} for p in groups], True)
    for pkg, expected in groups.items():
        asset = out/relative({'texture': pkg})
        check(list(atlas_pages(asset)) == sorted(expected), f'Unexpected atlas pages for {pkg}')
    print('Confirmed 34 Texture2D references and page sizes across 33 atlas assets')


def prepare(args, job, rows):
    job.mkdir(parents=True)
    check(subprocess.check_output([args.retoc, '--version'], text=True).strip()
          == 'retoc_cli 0.1.5', 'Expected retoc 0.1.5')
    stock = job/'stock'
    stock.mkdir()
    for file, expected in INPUTS.items():
        shutil.copyfile(args.paks/file, stock/file)
        check(digest(stock/file) == expected, f'Wrong stock input: {file}')
    audit_atlas(args.retoc, job, rows)
    extract(args.retoc, stock, job/'original', rows, True)
    images(args, job, rows)


def quality(job, r, decoded):
    import numpy as np
    from PIL import Image

    stem = name(r)
    ref = np.asarray(Image.open(job/'hd'/(stem+'.png')), dtype=np.int16)
    actual = np.asarray(Image.open(decoded), dtype=np.int16)
    original = np.asarray(Image.open(job/'source'/(stem+'.dds')), dtype=np.int16)
    check(ref.shape == actual.shape == (r['atlas_size'][1], r['atlas_size'][0], 4), stem)
    # Average 2x2 regions to compare coverage against the original mip.
    h, w = original.shape[:2]
    small = actual.reshape(h, 2, w, 2, 4).mean(axis=(1, 3))
    mask = original[:, :, 3] > 200
    retained = (small[:, :, 3][mask] >= 128).mean()
    rgb = np.abs(actual[:, :, :3]-ref[:, :, :3])[ref[:, :, 3] > 200].mean()
    alpha = np.abs(actual[:, :, 3]-ref[:, :, 3]).mean()
    source_rgb = np.abs(small[:, :, :3]-original[:, :, :3])[mask].mean()
    check(actual[:, :, 3].max() > 200 and actual[:, :, 3].min() == 0 and
          retained > .99 and alpha < 3 and rgb < 10 and source_rgb < 26,
          f'{stem}: {retained=} {alpha=} {rgb=} {source_rgb=}')
    return dict(texture=r['texture'], source=r['png'], cooked=r['atlas_size'],
                format='PF_DXT5', mips=1, opaque_rgb_mae=round(float(rgb), 5),
                alpha_mae=round(float(alpha), 5), opaque_coverage_retained=round(float(retained), 6),
                source_rgb_mae_at_1x=round(float(source_rgb), 5), dds_sha256=digest(decoded))


def package(args, job, rows):
    active = [r for r in rows if r['action'] == 'waifu2x_2x']
    toc = job/(BASE+'.utoc')
    subprocess.run([args.retoc, 'to-zen', job/'edit', toc, '--version', 'UE4_26', '--no-parallel'], check=True)
    check(struct.unpack_from('<I', toc.read_bytes(), 24)[0] == 29, 'Expected 29 chunks')
    archive = job/'LilyRuntime-SpineHD-2x.zip'
    files = {}
    with zipfile.ZipFile(archive, 'x') as z:
        for ext in ('pak', 'ucas', 'utoc'):
            file = toc.with_suffix('.'+ext)
            member = zipfile.ZipInfo('~mods/'+file.name, (1980, 1, 1, 0, 0, 0))
            member.create_system = 0
            z.writestr(member, file.read_bytes(), zipfile.ZIP_DEFLATED, compresslevel=9)
            files[member.filename] = digest(file)
    mount = job/'mount'
    mount.mkdir()
    with zipfile.ZipFile(archive) as z:
        check(z.namelist() == list(files) and z.testzip() is None, 'ZIP layout or CRC')
        for path, expected in files.items():
            file = mount/Path(path).name
            file.write_bytes(z.read(path))
            check(digest(file) == expected, path)
    subprocess.run([args.retoc, 'verify', mount/toc.name], check=True)
    for path in (job/'stock').glob('global.*'):
        shutil.copyfile(path, mount/path.name)
    extract(args.retoc, mount, job/'check', active, False)
    (job/'decoded').mkdir()
    metrics = []
    for r in active:
        _, e, off, _ = inspect(job/'check'/relative(r), r, r['atlas_size'])
        pixels = bc3(job/'dds'/(name(r)+'.dds'), *r['atlas_size'])
        check(e[off:-28] == pixels, name(r))
        decoded = job/'decoded'/(name(r)+'.dds')
        decoded.write_bytes(dds_header(*r['atlas_size'])+pixels)
        metrics.append(quality(job, r, decoded))
    report = dict(el_steam_build='8834157', sha256=digest(archive), files_sha256=files,
                  archive=archive.name, bytes=archive.stat().st_size, pages=metrics)
    (job/'verification.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    print(archive, report['sha256'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('paks', 'retoc', 'waifu', 'texconv', 'job'):
        parser.add_argument('--'+key, type=Path, required=True)
    parser.add_argument('--ffmpeg', default='ffmpeg')
    args = parser.parse_args()
    for key in ('paks', 'retoc', 'waifu', 'texconv'):
        setattr(args, key, getattr(args, key).resolve(strict=True))
    job = args.job.resolve()
    rows = pages()
    prepare(args, job, rows)
    package(args, job, rows)

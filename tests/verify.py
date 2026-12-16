"""Compare fresh stock and HD material captures against the page manifest."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(test, message):
    if not test:
        raise ValueError(message)


def collect(root, phase, pages, report, hd):
    folder = root/phase
    if hd:
        require((root/'zip.sha256').read_text().strip() == report['sha256'], 'Wrong archive')
        actual = {}
        for line in (root/'files.sha256').read_text().splitlines():
            digest, file = line.split()
            actual['~mods/'+file] = digest
        require(actual == report['files_sha256'], 'Wrong mounted files')
    else:
        require(not (root/'zip.sha256').exists(), 'Unexpected stock patch')
    require((folder/'exit.txt').read_text().strip() == '0' and (folder/'done').exists(), folder)
    events = (folder/'events.txt').read_text().splitlines()
    expected = {}
    for r in pages:
        role = r['role']
        key = r['texture']
        if phase == 'roster' and role != 'launched-ability':
            expected[key] = role
        if phase == 'companion' and r['companion']:
            expected[key] = 'equipped-companion'
        if phase == 'special' and key.split('/')[4][:5] in ('p0001','s5020','s5021'):
            expected[key] = role
    by_path = {r['texture']:r for r in pages}
    samples = {}
    for line in (folder/'bindings.tsv').read_text().splitlines():
        unit, role, frame, slot, path, w, h, param, actor = line.split('\t')
        require(path in expected and path not in samples and role == expected[path], line)
        require(unit == path.split('/')[4][:5] and param == 'SpriteTexture', line)
        require([int(w),int(h)] == by_path[path]['atlas_size' if hd else 'png'], line)
        samples[path] = dict(actor=actor, role=role, frame=int(frame), slot=int(slot),
                             width=int(w), height=int(h))
    require(set(samples) == set(expected), f'{folder}: missing {set(expected)-set(samples)}')
    if phase == 'special':
        require('MP before 100' in events and 'MP after 0' in events, 'Missing MP change')
    elif phase == 'roster':
        require('ReplaceSpineData p0006' in events, 'Missing sixth outfit')
        slots = {s['slot'] for path,s in samples.items() if '/s2112_Ork/' in path}
        require(slots == {0,1}, 'Expected both Ork slots')
    print(folder, len(samples), 'verified')
    return dict(map=events[0], events=events, samples=samples)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('stock', 'hd', 'verification', 'out'):
        p.add_argument('--'+arg, type=Path, required=True)
    p.add_argument('--stock-special', type=Path)
    p.add_argument('--hd-special', type=Path)
    args = p.parse_args()
    pages = json.loads((ROOT/'data/pages.json').read_text())['entries']
    report = json.loads(args.verification.read_text())
    require(len(pages) == 34 and len(report['pages']) == 28, 'Page count')
    require({r['texture'] for r in pages if r['action']=='waifu2x_2x'} ==
            {r['texture'] for r in report['pages']}, 'Unexpected replacement set')
    results = {'zip_sha256':report['sha256'], 'parameter':'SpriteTexture'}
    for variant in ('stock', 'hd'):
        results[variant] = {}
        for phase in ('roster', 'companion', 'special'):
            base = getattr(args, variant)
            if phase == 'special':
                base = getattr(args, variant+'_special') or base
            results[variant][phase] = collect(base, phase, pages, report, variant=='hd')
    for phase in ('roster','companion','special'):
        require(results['stock'][phase]['map']==results['hd'][phase]['map'], phase)
    args.out.write_text(json.dumps(results, indent=2)+'\n', encoding='utf8')

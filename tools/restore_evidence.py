"""Evidenceのファイル単位保全パックを検索・検証・復元する。"""
import argparse
import hashlib
import json
import re
import zipfile
from pathlib import Path, PurePosixPath


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_index(index_path, manifest_path):
    index = json.loads(index_path.read_text(encoding='utf-8'))
    raw = manifest_path.read_bytes()
    require(len(raw) == index['member_index']['bytes'] and sha(raw) == index['member_index']['sha256'], 'member-index SHA/size mismatch')
    manifest = json.loads(raw)
    require(index['evidence_id'] == manifest['evidence_id'] and manifest['storage_mode'] == 'member_content_addressed', 'manifest identity')
    packs = {p['name']: p for p in index['packs']}
    require(len(packs) == len(index['packs']), 'duplicate pack')
    require(set(packs) == {p['name'] for p in manifest['packs']}, 'pack inventory')
    for p in manifest['packs']:
        q = packs[p['name']]
        require(p['sha256'] == q['sha256'] and p['bytes'] == q['bytes'], 'pack metadata')
        require(re.fullmatch(r'evidence-pack-\d{3,}\.zip', p['name']), 'unsafe pack name')
    sources = {s['id']: s for s in manifest['sources']}
    require(len(sources) == len(manifest['sources']), 'duplicate source')
    require({(s['id'], s['archive_sha256'], s['archive_bytes']) for s in sources.values()} == {(s['id'], s['sha256'], s['bytes']) for s in index['sources']}, 'source archive inventory')
    referenced = set()
    for s in sources.values():
        paths = {m['path']: m for m in s['members']}
        require(len(paths) == len(s['members']), 'duplicate member path')
        for m in s['members']:
            path = PurePosixPath(m['path'])
            require(not path.is_absolute() and '..' not in path.parts and '\\' not in m['path'] and ':' not in m['path'], 'unsafe member path')
            require(re.fullmatch(r'[a-f0-9]{64}', m['sha256']) and m['bytes'] >= 0, 'invalid member metadata')
            if m['status'] == 'retained':
                obj = manifest['objects'][m['sha256']]
                require(obj['bytes'] == m['bytes'] and obj['pack'] in packs, 'object mapping')
                referenced.add(m['sha256'])
            else:
                require(m['status'] == 'derived_omitted', 'unknown retention status')
                original = paths[m['original_path']]
                require(original['status'] == 'retained' and original['sha256'] == m['original_sha256'], 'missing original of derivative')
    require(referenced == set(manifest['objects']), 'unreferenced objects')
    return index, manifest, packs, sources


def select(source, paths):
    members = source['members']
    if paths:
        selected = [m for m in members if m['path'] in paths]
        require(len(selected) == len(set(paths)), 'unknown member path')
        return selected
    return members


def needed(members, manifest):
    return sorted({manifest['objects'][m['sha256']]['pack'] for m in members if m['status'] == 'retained'})


def verify_pack(directory, pack, objects):
    path = directory / pack['name']
    require(path.is_file() and path.stat().st_size == pack['bytes'] and file_sha(path) == pack['sha256'], 'pack SHA/size mismatch: ' + pack['name'])
    expected = {h for h, obj in objects.items() if obj['pack'] == pack['name']}
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(expected) and set(names) == {'objects/' + h for h in expected}, 'pack contents mismatch')
        for h in expected:
            data = z.read('objects/' + h)
            require(len(data) == objects[h]['bytes'] and sha(data) == h, 'object SHA/size mismatch: ' + h)
    return len(expected)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['list', 'plan', 'verify', 'restore'])
    p.add_argument('--index', required=True, type=Path)
    p.add_argument('--manifest', required=True, type=Path)
    p.add_argument('--packs-dir', type=Path, default=Path('.'))
    p.add_argument('--source')
    p.add_argument('--path', action='append', default=[])
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    index, manifest, packs, sources = read_index(a.index, a.manifest)
    if a.command == 'list':
        for s in sources.values():
            print(s['id'], len(s['members']), s['archive_name'])
        return
    if a.command == 'verify':
        count = sum(verify_pack(a.packs_dir, pack, manifest['objects']) for pack in packs.values())
        require(count == len(manifest['objects']), 'object count')
        print(f'PASS: {len(sources)} sources, {len(packs)} packs, {count} unique retained objects')
        return
    require(a.source in sources, 'provide valid --source')
    members = select(sources[a.source], a.path)
    plan = needed(members, manifest)
    omitted = [m for m in members if m['status'] == 'derived_omitted']
    if a.command == 'plan':
        print(json.dumps({'source': a.source, 'packs': [packs[n] for n in plan], 'derived_omitted': omitted}, ensure_ascii=False, indent=2))
        return
    require(a.output is not None, 'provide --output')
    # 全必要パックの照合を終えてから復元する。既存出力は上書きしない。
    for n in plan:
        verify_pack(a.packs_dir, packs[n], manifest['objects'])
    root = a.output.resolve()
    retained = [m for m in members if m['status'] == 'retained']
    for m in retained:
        target = (root / m['path']).resolve()
        require(target.is_relative_to(root) and not target.exists(), 'unsafe or existing output: ' + m['path'])
    for n in plan:
        with zipfile.ZipFile(a.packs_dir / n) as z:
            for m in retained:
                if manifest['objects'][m['sha256']]['pack'] == n:
                    data = z.read('objects/' + m['sha256'])
                    target = (root / m['path']).resolve()
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open('xb') as f:
                        f.write(data)
                    require(file_sha(target) == m['sha256'], 'restored file SHA mismatch')
    print(f'PASS: {len(retained)} retained members restored; {len(omitted)} derived files intentionally omitted')
    for m in omitted:
        print('REGENERATE:', m['path'], '<-', m['original_path'], '(' + m['recipe'] + ')')


if __name__ == '__main__':
    main()

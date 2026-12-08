"""検証結果キャッシュ。既存Evidenceを変更せず、厳密一致の再利用候補を返す。"""
import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIGEST = re.compile(r'[0-9a-f]{64}')
COMMIT = re.compile(r'(?:[0-9a-f]{40}|[0-9a-f]{64})')
IDENTITY_FIELDS = {'repository', 'scope', 'target_commit', 'baseline_commit',
                   'environment_sha256', 'inputs_sha256', 'contract_sha256',
                   'harness_sha256', 'external_state_sha256'}
CACHE_FIELDS = {'schema_version', 'identity', 'observed_at', 'valid_until',
                'execution_status', 'result_file', 'files'}
MAX_AGE = dt.timedelta(days=30)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def stamp(value):
    require(isinstance(value, str), 'timestamp must be string')
    t = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(t.tzinfo is not None, 'timezone required')
    return t.astimezone(dt.timezone.utc)


def now():
    return dt.datetime.now(dt.timezone.utc)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(identity):
    require(isinstance(identity, dict) and set(identity) == IDENTITY_FIELDS,
            'identity fields must be exact')
    for k in ('repository', 'scope'):
        require(isinstance(identity[k], str) and identity[k].strip()
                and identity[k] == identity[k].strip(), 'invalid ' + k)
    require(re.fullmatch(r'[^/\s]+/[^/\s]+', identity['repository']), 'repository owner/name required')
    for k in ('target_commit', 'baseline_commit'):
        require(isinstance(identity[k], str) and COMMIT.fullmatch(identity[k]), 'invalid ' + k)
    for k in IDENTITY_FIELDS - {'repository', 'scope', 'target_commit', 'baseline_commit'}:
        require(isinstance(identity[k], str) and DIGEST.fullmatch(identity[k]), 'invalid ' + k)
    raw = json.dumps(identity, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()


def manifests(root):
    return sorted((root / 'projects').glob('*/*/*/manifest.json'))


def locate(root, evidence_id):
    paths = [p for p in manifests(root) if read(p)['id'] == evidence_id]
    require(len(paths) == 1, 'unknown or ambiguous evidence ID')
    return paths[0]


def member(directory, name):
    require(isinstance(name, str) and name and '\\' not in name and ':' not in name, 'unsafe file path')
    relative = Path(name)
    require(not relative.is_absolute() and '..' not in relative.parts, 'unsafe file path')
    p = (directory / relative).resolve()
    require(p.is_relative_to(directory.resolve()) and p.is_file(), 'missing or unsafe evidence file: ' + name)
    require(relative.as_posix() == name and name not in ('cache.json', 'cache-invalidated.json'), 'invalid reference')
    return p


def check(p, cache, at):
    m = read(p)
    require(isinstance(cache, dict) and set(cache) == CACHE_FIELDS and cache['schema_version'] == 1,
            'cache schema mismatch')
    key = fingerprint(cache['identity'])
    require(m['ingest_mode'] == 'prospective', 'retrospective evidence is history only')
    require(cache['execution_status'] in ('PASS', 'FAIL'), 'non-executed or inconclusive result')
    observed, expires = stamp(cache['observed_at']), stamp(cache['valid_until'])
    require(observed <= at and observed < expires <= observed + MAX_AGE, 'invalid validity window')
    require(observed.date() >= dt.date.fromisoformat(m['source_date']) - dt.timedelta(days=1), 'observation precedes source date')
    files = cache['files']
    require(isinstance(files, list) and files, 'missing evidence references')
    seen = set()
    for ref in files:
        require(isinstance(ref, dict) and set(ref) == {'path', 'sha256'}, 'invalid evidence reference')
        name = ref['path']
        require(isinstance(name, str) and name not in seen, 'duplicate file reference')
        require(isinstance(ref['sha256'], str) and DIGEST.fullmatch(ref['sha256']), 'invalid evidence digest')
        require(sha(member(p.parent, name)) == ref['sha256'], 'evidence SHA mismatch: ' + name)
        seen.add(name)
    require('manifest.json' in seen and cache['result_file'] in seen and cache['result_file'] != 'manifest.json',
            'manifest and separate structured result required')
    require(Path(cache['result_file']).suffix in ('.json', '.csv', '.jsonl'), 'structured result required')
    if 'metrics' in m:
        require(m['metrics']['path'] in seen, 'metrics missing from cache evidence')
    return key, expires


def status(p, at):
    path = p.parent / 'cache.json'
    if not path.exists():
        return 'HISTORY_ONLY', None, None
    try:
        cache = read(path)
        key, expires = check(p, cache, at)
        invalid = p.parent / 'cache-invalidated.json'
        if invalid.exists():
            event = read(invalid)
            require(set(event) == {'cache_key', 'at', 'reason'} and event['cache_key'] == key
                    and isinstance(event['reason'], str) and event['reason'].strip()
                    and stamp(cache['observed_at']) <= stamp(event['at']) <= at, 'invalid invalidation event')
            return 'INVALIDATED', key, event['reason']
        if at >= expires:
            return 'EXPIRED', key, None
        return 'CANDIDATE', key, None
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as e:
        return 'BROKEN', None, str(e)


def lookup(root, identity, at):
    key = fingerprint(identity)
    matches = []
    for p in manifests(root):
        cache_path = p.parent / 'cache.json'
        if not cache_path.exists():
            continue
        try:
            if fingerprint(read(cache_path)['identity']) != key:
                continue
        except (ValueError, OSError, KeyError, TypeError, AttributeError):
            continue
        state, _, reason = status(p, at)
        m = read(p)
        matches.append({'id': m['id'], 'state': state, 'decision': m['decision'],
                        'execution_status': read(cache_path).get('execution_status'),
                        'manifest': p.relative_to(root).as_posix(), 'reason': reason})
    candidates = [m for m in matches if m['state'] == 'CANDIDATE']
    # 独立試行・矛盾・複数候補を自動的に一つへ縮約しない。
    if len(candidates) == 1 and len(matches) == 1:
        result = 'HIT_CANDIDATE'
    elif candidates:
        result = 'REVIEW_REQUIRED'
    else:
        result = 'MISS'
    return {'status': result, 'cache_key': key, 'matches': matches,
            'skip_execution_authorized': False}


def register(root, evidence_id, cache, at):
    p = locate(root, evidence_id)
    check(p, cache, at)
    require(stamp(cache['valid_until']) > at, 'cannot register expired result')
    require(not (p.parent / 'cache-invalidated.json').exists(), 'invalidated record cannot be registered again')
    with (p.parent / 'cache.json').open('x', encoding='utf-8') as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
        f.write('\n')


def invalidate(root, evidence_id, reason, at):
    require(isinstance(reason, str) and reason.strip(), 'reason required')
    p = locate(root, evidence_id)
    state, key, _ = status(p, at)
    require(state in ('CANDIDATE', 'EXPIRED'), 'no valid cache to invalidate')
    with (p.parent / 'cache-invalidated.json').open('x', encoding='utf-8') as f:
        json.dump({'cache_key': key, 'at': at.isoformat(), 'reason': reason}, f, ensure_ascii=False, indent=2)
        f.write('\n')


def inventory(root, at):
    out = []
    for p in manifests(root):
        m = read(p)
        state, key, reason = status(p, at)
        out.append({'id': m['id'], 'project': m['project'], 'title': m['title'],
                    'tags': m['tags'], 'decision': m['decision'], 'state': state,
                    'key': key, 'reason': reason})
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    q = sub.add_parser('search')
    q.add_argument('term', nargs='?', default='')
    q = sub.add_parser('lookup')
    q.add_argument('identity', type=Path)
    q = sub.add_parser('register')
    q.add_argument('id')
    q.add_argument('metadata', type=Path)
    q = sub.add_parser('invalidate')
    q.add_argument('id')
    q.add_argument('--reason', required=True)
    sub.add_parser('validate')
    sub.add_parser('prune', help='期限切れ・無効化済み候補の一覧のみ。削除しない')
    args = parser.parse_args()
    at = now()
    if args.command == 'lookup':
        result = lookup(ROOT, read(args.identity), at)
    elif args.command == 'register':
        register(ROOT, args.id, read(args.metadata), at)
        result = {'registered': args.id}
    elif args.command == 'invalidate':
        invalidate(ROOT, args.id, args.reason, at)
        result = {'invalidated': args.id}
    else:
        result = inventory(ROOT, at)
        if args.command == 'search':
            result = [r for r in result if args.term.casefold() in json.dumps(r, ensure_ascii=False).casefold()]
        elif args.command == 'prune':
            result = [r for r in result if r['state'] in ('EXPIRED', 'INVALIDATED', 'BROKEN')]
        elif args.command == 'validate':
            broken = [r for r in result if r['state'] == 'BROKEN']
            print(json.dumps({'records': len(result), 'broken': broken}, ensure_ascii=False, indent=2))
            return int(bool(broken))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)

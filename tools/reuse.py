import argparse, collections, csv, datetime, json, re, statistics, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / 'indexes/experiments.jsonl'
LABELS = {'l1':'Playwright recordVideo','l1-window':'Playwright 区間録画','l2':'OBS x264 30fps','l3':'OBS AMD AMF 30fps','l4':'OBS AMD AMF 60fps','l5-30':'Chrome Native 30fps','l5-60':'Chrome Native 60fps','b0':'録画なし','r0-pr58':'PR #58 EF30','r0-pr61':'PR #61 EF30'}
def require(condition, message):
    if not condition:
        raise ValueError(message)
def entries():
    return [json.loads(l) for l in INDEX.read_text(encoding='utf-8').splitlines() if l.strip()]
def load(x):
    p = (ROOT / x['path']).resolve()
    require(p.is_relative_to(ROOT / 'projects'), 'unsafe manifest path')
    return p.parent, json.loads(p.read_text(encoding='utf-8'))
def rows(p, m):
    name = m['metrics']['path']
    require(Path(name).name == name, 'unsafe metrics path')
    with (p / name).open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == m['metrics']['columns'], 'columns')
        return list(reader)
def collect_index():
    result = []
    seen = set()
    for p in sorted((ROOT / 'projects').glob('*/*/*/manifest.json')):
        m = json.loads(p.read_text(encoding='utf-8'))
        require(m['schema_version'] == 1, 'schema version')
        require(re.fullmatch(r'DV-[0-9]{8}-[0-9]{3,}', m['id']), 'invalid ID')
        require(m['id'] not in seen and m['id'] == p.parent.name, 'duplicate or mismatched ID')
        require(m['project'] == p.parent.parent.parent.name, 'project mismatch')
        require(p.parent.parent.name == m['source_date'][:4], 'year mismatch')
        datetime.date.fromisoformat(m['source_date'])
        require(m['ingest_mode'] in {'retrospective','prospective'}, 'ingest mode')
        require(m['decision'] in {'ADOPT','CONDITIONAL','REJECT','HOLD'}, 'decision')
        require(isinstance(m['title'], str) and bool(m['title'].strip()), 'title')
        require(all(isinstance(m[k], list) and all(isinstance(v,str) for v in m[k]) for k in ('tags','limits')), 'tags or limits')
        seen.add(m['id'])
        result.append(dict(id=m['id'], project=m['project'], title=m['title'], tags=m['tags'], path=p.relative_to(ROOT).as_posix(), decision=m['decision'], source_date=m['source_date']))
    return result
def validate():
    indexed = entries()
    require(indexed == collect_index(), 'Index stale; run index')
    require(indexed, 'no evidence')
    for x in indexed:
        p,m = load(x)
        if 'metrics' not in m:
            continue
        r = rows(p,m)
        require(len(r) == m['metrics']['row_count'] == len({v['id'] for v in r}), 'trial count or duplicate')
        require(collections.Counter(v['bench_status'] for v in r) == collections.Counter(m['original_result']['outcomes']), 'outcomes')
        for v in r:
            require(bool(v['original']) == bool(v['sha256']), 'artifact reference')
            if v['sha256']:
                require(re.fullmatch(r'[0-9a-f]{64}',v['sha256']), 'digest format')
            for k in ('effective_fps','pts_max_ms','raf_p95_ms'):
                if v[k]:
                    require(math.isfinite(float(v[k])) and float(v[k]) >= 0, 'invalid metric')
        require(sum(bool(v['original']) for v in r) == m['original_result']['originalCount'], 'video references')
        require(re.fullmatch(r'[0-9a-f]{64}',m['original_archive']['sha256']), 'archive digest format')
    print(f'PASS: {len(indexed)} records; index, basic contract, selected rows and digest format. Source archive and digest contents not verified.')
def report(x):
    p,m=load(x); r=rows(p,m); groups=collections.defaultdict(list)
    for row in r:
        if row['bench_status'] != 'diagnostic':
            groups[(row['suite'],row['method'])].append(row)
    def med(rs,k):
        vals=[float(v[k]) for v in rs if v.get(k)]
        return f'{statistics.median(vals):.1f}' if vals else '—'
    print('# 保存済みEvidenceから再生成した比較資料\n')
    print(f"ID: {m['id']} / {m['project']} / 元実験: {m['source_date']} / {m['ingest_mode']}\n")
    print('選択列CSVから計算した中央値。診断は比較表から除外。PASSは元実験の判定で正式採用とは異なる。\n')
    print('| 対象 | 方式 | 品質PASS/試行 | 実効FPS | 最大PTS間隔中央値(ms) | rAF p95中央値(ms) |')
    print('|---|---|---:|---:|---:|---:|')
    for (suite,method),rs in sorted(groups.items()):
        print(f"| {suite} | {LABELS.get(method,method)} | {sum(v['bench_status']=='pass' for v in rs)}/{len(rs)} | {med(rs,'effective_fps')} | {med(rs,'pts_max_ms')} | {med(rs,'raf_p95_ms')} |")
    c=collections.Counter(v['bench_status'] for v in r)
    print(f"\n全{len(r)}試行: PASS {c['pass']}、FAIL {c['failed']}、診断 {c['diagnostic']}。\n")
    print('## 判断と制約\n' + m['decision'] + ': ' + m['reason'])
    for lim in m['limits']:
        print('- '+lim)
    print(f"\n根拠: {x['path']} と同じディレクトリの {m['metrics']['path']}。試行ID・元動画への参照を保持。")
    print(f"元ZIP: {m['original_archive']['filename']} / SHA-256: {m['original_archive']['sha256']}")
if __name__ == '__main__':
    a=argparse.ArgumentParser()
    a.add_argument('command',choices=['search','validate','report','index'])
    a.add_argument('term',nargs='?',default='')
    q=a.parse_args()
    if q.command=='validate':
        validate()
    elif q.command=='index':
        records=collect_index()
        INDEX.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records),encoding='utf-8')
    elif q.command=='search':
        for x in entries():
            if q.term.casefold() in json.dumps(x,ensure_ascii=False).casefold():
                print(x['id'],x['title'],x['path'])
    else:
        match=[x for x in entries() if x['id']==q.term]
        require(len(match)==1,'Unknown or ambiguous ID')
        report(match[0])

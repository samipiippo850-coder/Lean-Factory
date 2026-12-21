"""Recompute public metrics locally. No model, Lean or third-party package required."""
from pathlib import Path
import csv
from collections import Counter

def rows(file):
    with (Path(__file__).parent/'results'/file).open(encoding='utf8', newline='') as f:
        yield from csv.DictReader(f)

def summarize():
    runs = {model: {} for model in ('SFT', 'GRPO', 'OPD')}
    for row in rows('paired.csv'):
        dest = runs[row['model']]
        key = row['name'], int(row['train']), int(row['infer'])
        if key in dest:
            raise ValueError(f'Duplicate trial {key}')
        dest[key] = {k: int(row[k]) for k in ('steps','first','failed','ok','recovered','multi')}
    expected = {(k[0], t, i) for k in runs['SFT'] for t in (101,202,303) for i in (17,42,2026)}
    print('model  cumulative solved by steps 1–4  final rate  unique solved')
    for name, model in runs.items():
        if model.keys() != expected or len(model) != 630:
            raise ValueError('Incomplete paired evaluation')
        curve = [sum(r['ok'] and r['steps'] <= j for r in model.values()) for j in range(1,5)]
        solved = {key[0] for key, r in model.items() if r['ok']}
        print(name, curve, f'{curve[-1]/len(model):.2%}', len(solved))
    for name in ('GRPO','OPD'):
        pairs = [(a, runs[name][k]) for k,a in runs['SFT'].items()]
        outcomes = Counter(b['ok']-a['ok'] for a,b in pairs)
        common = [(a,b) for a,b in pairs if a['failed'] and b['failed']]
        print(name, 'vs SFT wins/losses', outcomes[1], outcomes[-1], 'both failed first', len(common),
              'recovered (SFT, alternative)', [sum(pair[i]['ok'] for pair in common) for i in [0,1]])
    print('Rehearsal only, Qwen outcomes by goal')
    print(Counter((r['goal'],r['outcome']) for r in rows('rehearsal.csv') if r['agent']=='qwen'))

if __name__ == '__main__':
    summarize()

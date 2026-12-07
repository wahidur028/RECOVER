"""Check the December 3 submission against the projected, frozen evidence."""
import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'evidence'
STUDY_KEYS = ('cohort', 'dataset', 'example_id')
CONTROL_NAMES = ('Append two', 'Append four', 'Title only')


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as stream:
        return list(csv.DictReader(stream))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def values(label, actual, expected, precision):
    printed = tuple(round(x, p) for x, p in zip(actual, precision, strict=True))
    require(printed == tuple(expected), f'{label}: got {printed}, expected {expected}')
    print(label, *printed, sep=' | ')


def verify_files():
    for entry in (ROOT / 'SHA256SUMS').read_text().splitlines():
        digest, name = entry.split('  ', 1)
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, f'Checksum mismatch: {name}')


def paired(records, group, keys, per_cell):
    groups = defaultdict(dict)
    for row in records:
        index = tuple(row[k] for k in keys)
        group_rows = groups[row[group]]
        require(index not in group_rows, f'Duplicate {row[group]} {index}')
        group_rows[index] = row
    reference = set(next(iter(groups.values())))
    cells = Counter(key[:2] for key in reference)
    strata = {(c,d) for c in ('101','102','103') for d in ('hotpotqa','2wiki','musique')}
    require(set(cells) == strata and set(cells.values()) == {per_cell}, 'Unexpected stratum sizes')
    for name, group_rows in groups.items():
        require(set(group_rows) == reference, f'Unpaired keys for {name}')
    return groups


def mean(records, field):
    return fmean(float(row[field]) for row in records)


def frozen_keys():
    keys = set()
    all_ids = set()
    for cohort in ('101','102','103'):
        for dataset in ('hotpotqa','2wiki','musique'):
            ids=(ROOT/f'manifests/seed{cohort}/{dataset}_ids_seed{cohort}.txt').read_text().splitlines()
            require(len(ids)==len(set(ids))==500,'Frozen cohort has wrong size or duplicate IDs')
            for example_id in ids:
                require((dataset,example_id) not in all_ids,'Question overlaps two cohorts')
                all_ids.add((dataset,example_id))
                keys.add((cohort,dataset,example_id))
    return keys


def primary():
    cohort = rows('primary.csv')
    require(sorted((r['cohort'],r['variant']) for r in cohort) == [(x,'B') for x in ('101','102','103')], 'Wrong primary cohort or scoring variant')
    scores = [mean(cohort, k) for k in ('BACKBONE_f1','LER_f1','POOL_f1','BACKBONE_em','LER_em')]
    values('Fig 2 / S3, baseline, LER and pool F1; baseline and LER EM', scores, (.5114,.6357,.6499,.4271,.5384),(4,)*5)
    base,ler,pool = scores[:3]
    values('Relative F1 gain and whole-pool gain retained (%)', ((ler/base-1)*100,(ler-base)/(pool-base)*100),(24.3,89.8),(1,1))
    triggers = rows('triggers.csv')
    require(len({tuple(r[k] for k in STUDY_KEYS) for r in triggers})==len(triggers)==1462,'Wrong primary trigger set')
    def counts(group):
        return len(group),sum(r['answered']=='True' for r in group),sum(float(r['em']) for r in group)
    for c,expected in zip(('101','102','103'),((473,192,153),(496,227,168),(493,239,180))):
        values('Table I, triggers / answers / exact, cohort '+c, counts([r for r in triggers if r['cohort']==c]),expected,(0,0,0))
    residual = [r for r in triggers if r['answered']=='False']
    values('Fig 5, residual / incomplete / complete', (len(residual),sum(r['visible']=='False' for r in residual),sum(r['visible']=='True' for r in residual)),(804,404,400),(0,0,0))


def matched(bootstrap):
    groups = paired(rows('matched.csv'),'policy',STUDY_KEYS,500)
    require(set(groups)=={'LER',*CONTROL_NAMES},'Wrong Table II controls')
    ler = groups['LER']
    require(set(ler)==frozen_keys(),'Table II rows differ from the registered 4,500 questions')
    for ctl, target in zip(CONTROL_NAMES,(.0455,.0091,.0157)):
        delta = fmean(float(v['f1'])-float(groups[ctl][k]['f1']) for k,v in ler.items())
        values('Table II LER minus '+ctl,(delta,),(target,),(4,))
    values('Table II matched relative F1 gain (%)',((mean(ler.values(),'f1')/mean(groups['Append two'].values(),'f1')-1)*100,), (7.75,),(2,))
    if bootstrap:
        import numpy as np
        strata = defaultdict(list)
        for key in sorted(ler):
            strata[key[:2]].append([float(ler[key]['f1'])-float(groups[c][key]['f1']) for c in CONTROL_NAMES])
        cells = [np.array(v) for v in strata.values()]
        rng = random.Random(20261002)
        reps = 20000
        draws = np.empty((reps,3))
        for b in range(reps):
            draws[b] = np.mean([v[[rng.randrange(len(v)) for _ in v]].mean(axis=0) for v in cells],axis=0)
        draws.sort(axis=0)
        alpha=.05/3
        for i,(control,expected) in enumerate(zip(CONTROL_NAMES,((.0365,.0545),(.0018,.0165),(.0095,.0221)))):
            values('Table II adjusted bounds vs '+control,(draws[int(p*(reps-1)),i] for p in (alpha/2,1-alpha/2)),expected,(4,4))


def adapted():
    groups = paired(rows('baselines.csv'),'method',STUDY_KEYS,100)
    with (ROOT/'manifests/baselines_900.csv').open() as stream:
        manifest = [tuple(r[k] for k in STUDY_KEYS) for r in csv.DictReader(stream)]
    require(len(manifest)==len(set(manifest))==900 and set(manifest).issubset(frozen_keys()),'Invalid 900-question subset')
    require(set(groups['LER'])==set(manifest),'Table III uses the wrong 900 questions')
    timers = paired(rows('graph_timers.csv'),'method',STUDY_KEYS,100)
    expected = {
        'IRCoT':(.6166,.5189,4822,3.88,18.26),'Adaptive-RAG-style':(.5892,.4933,4189,3.93,17.38),
        'Search-o1':(.6090,.4811,8314,5.52,9.24),'THOR':(.5528,.4589,41588,32.04,159.92),
        'Iter-RetGen T=2':(.6705,.5678,6816,2,9.82),'ICR-Q':(.60,.5011,2574,1.81,9.61),
        'HippoRAG 2':(.6338,.5322,19330,24.42,38.57),'OG-RAG':(.2262,.1600,10737,2.28,56.55),
        'LER':(.6370,.5378,2481,1.77,9.59)}
    for method, target in expected.items():
        cohort = groups[method].values()
        time = mean(cohort,'time_s')
        if method in timers:
            require(timers[method].keys()==groups[method].keys(),'Timer rows do not match native graph run')
            time = sum(mean(timers[method].values(),f) for f in ('index_model_s','query_model_s','embed_index_s','embed_query_s'))
        metrics = (mean(cohort,'f1'),mean(cohort,'em'),mean(cohort,'tokens')+mean(cohort,'index_tokens'),mean(cohort,'calls')+mean(cohort,'index_calls'),time)
        values('Table III '+method,metrics,target,(4,4,0,2,2))


def ablation():
    cells = {(r['loc'],r['row'],r['col']):float(r['B_unrounded']) for r in rows('ablation.csv')}
    for loc,arm,target in [
        ('component-ablation','Question-only + title',(.3754,.3200,1.64)),
        ('component-ablation','Conditioned, no title',(.3544,.2911,1.68)),
        ('component-ablation','LER (k=2)',(.4155,.3379,1.62)),
        ('reader-controls','Re-read only',(.1299,.0972,1.88)),
        ('reader-controls','Legacy reader contract',(.3093,.2624,1.66)),
        ('reader-controls','k=2, no retry',(.3885,.3312,1.00))]:
        keys = ('Trigger F1','Trigger EM','Generations per abstention')
        values('Table IV exported summary '+arm,[cells['tab:'+loc,arm,k] for k in keys], target,(4,4,2))


def common():
    groups = paired(rows('common.csv'),'policy',(*STUDY_KEYS,'execution'),1500)
    expected = {'C':(.6413,3024,2.,11.46),'TOP6':(.5714,2277,1.33,7.80),'TOP8':(.6153,2544,1.28,7.87),'U2':(.6271,2138),'P2':(.6437,3359,1.25,8.78)}
    stats={}
    frozen=frozen_keys()
    for name,target in expected.items():
        matched_rows=groups[name]
        repeats=defaultdict(set)
        for *qid,execution in matched_rows: repeats[tuple(qid)].add(execution)
        require(set(repeats)==frozen and all(s=={'1','2','3'} for s in repeats.values()),'Wrong repeated-execution frame')
        group=matched_rows.values()
        stats[name]=[mean(group,'f1'),mean(group,'input_tokens')+mean(group,'output_tokens'),mean(group,'reader_calls'),mean(group,'policy_s')]
        values('S18 '+name,stats[name][:len(target)],target,(4,0,2,2)[:len(target)])
    c,p=stats['C'],stats['P2']
    values('S74 F1 difference, token saving (%), added time (s)',(c[0]-p[0],100*(1-c[1]/p[1]),c[3]-p[3]),(-.0023,10.,2.67),(4,1,2))


def support_and_cost():
    triggers = {tuple(r[k] for k in STUDY_KEYS):r for r in rows('triggers.csv')}
    for policy,target in (('LER',646),('Append two',343),('Title only',532),('Append four',612)):
        subset = [r for r in rows('support.csv') if r['policy']==policy]
        require(len(subset)==len(triggers) and {tuple(r[k] for k in STUDY_KEYS) for r in subset}==set(triggers), 'Support questions misaligned')
        initial = [r for r in subset if r['initial_class']=='B']
        values('S16/S9 support completion '+policy,(len(initial),sum(int(r['support_complete_after']) for r in initial)),(1056,target),(0,0))
    total={}
    for arm in ('LER_MATCHED','POOL_MATCHED'):
        cohort=[r for r in rows('repair_cost.csv') if r['arm']==arm]
        require(len(cohort)==len(triggers) and {tuple(r[k] for k in STUDY_KEYS) for r in cohort}==set(triggers),'Cost questions misaligned')
        total[arm]=[sum(int(r[f]) for r in cohort) for f in ('prompt_tokens','completion_tokens')]
    base=sum(int(r['base_in_total'])+int(r['base_out_total']) for r in rows('baseline_tokens.csv'))
    ler,pool=total['LER_MATCHED'],total['POOL_MATCHED']
    values('S10 after abstention, repair input and full-workload token savings (%)',
           (100*(1-ler[0]/pool[0]),100*(1-(base+sum(ler))/(base+sum(pool)))),(50.6,17.6),(1,1))


def other_figures():
    levels={(r['row'],r['col']):float(r['B_unrounded']) for r in rows('transfer_budget.csv')}
    values('Fig 4 reported trigger F1 for k=1,2,3,4',
           (levels[k,'Trigger F1'] for k in ('k=1','k=2 (LER)','k=3','k=4')),
           (.3195,.4155,.4294,.4472),(4,)*4)
    for row,target in [('Qwen3-30B-A3B (cohort 3)',.1112),('Open, P=20 (cohort 1)',.0347),('Open, P=50 (cohort 1)',.0538)]:
        values('Figs 8/9 reported F1 gain '+row,(levels[row,'F1 LER']-levels[row,'F1 RAG'],),(target,),(4,))
    expected={'LER minus Append two':(.0224,.0147,.0302),'LER minus Title only':(.0117,.0057,.0177),'LER minus Append four':(.0041,-.0027,.0110)}
    exclusion=rows('exclusion.csv')
    for contrast,target in expected.items():
        item,=[r for r in exclusion if r['contrast']==contrast]
        require(int(item['n'])==4171,'Wrong exclusion population')
        values('Fig 6 reported contrast '+contrast,[float(item[k]) for k in ('delta','ci98_3333_lo','ci98_3333_hi')],target,(4,4,4))
    item,=[r for r in rows('title.csv') if r['contrast']=='d_removed']
    values('Fig 7 reported title-removed contrast',[float(item[k]) for k in ('delta','bonf_lo','bonf_hi')],(.0312,.0222,.0402),(4,4,4))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bootstrap', action='store_true', help='also regenerate the three adjusted Table II F1 intervals (NumPy, 20,000 replicates)')
    args=parser.parse_args()
    verify_files()
    primary()
    matched(args.bootstrap)
    adapted()
    ablation()
    support_and_cost()
    other_figures()
    common()
    print('All requested publication-precision checks passed.')


if __name__=='__main__':
    main()

from pathlib import Path
import csv, json, subprocess, hashlib
import argparse

parser=argparse.ArgumentParser(description="Rebuild the published numeric CSV projections from the pinned Git checkout and native graph rows.")
parser.add_argument("--upstream",required=True,type=Path)
parser.add_argument("--graph-study",required=True,type=Path,help="study/ in the extracted, registered graph handover")
parser.add_argument("--out",required=True,type=Path,help="new directory for the regenerated evidence")
args=parser.parse_args()
U=args.upstream.resolve()
D=U/"results/ler_tkde_validation_v1"
A=args.out.resolve()
if subprocess.check_output(["git","-C",str(U),"rev-parse","HEAD"],text=True).strip()!="ce2b0072ca1156389b1a7ca6a5b2e83d21176f53":
    parser.error("Use the pinned integration commit ce2b007")
A.mkdir(parents=True,exist_ok=False)
records={}
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,fields,rows,origin):
    with (A/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
    records[name]=origin
def project(src,name,fields, select=lambda r:True):
    f=D/src
    with f.open() as h:
        write(name,fields.split(),(r for r in csv.DictReader(h) if select(r)),{'source':str(f.relative_to(U)),'sha256':digest(f)})
project('alias_sensitivity_v1/outputs/summary/main_recovery.csv','primary.csv','cohort variant BACKBONE_f1 BACKBONE_em LER_f1 LER_em POOL_f1 POOL_em',lambda r:r['variant']=='B' and r['cohort'] in {'101','102','103'})
project('residual_abstention_nov06/records/triggers_1462.csv','triggers.csv','cohort dataset example_id class answered visible em')
project('closure_oct27/outputs/fourpolicy_policy_scores_B.csv','matched.csv','cohort dataset example_id policy f1 em')
project('graph_ontology_baselines_v1/analysis/per_question_go.csv','baselines.csv','cohort dataset example_id method f1 em tokens calls time_s index_tokens index_calls')
project('cost_analysis_v2/export/per_question.csv','common.csv','cohort dataset example_id execution policy f1 em input_tokens output_tokens reader_calls policy_s prep_s qrank_s',lambda r:r['policy'] in {'C','P2','TOP4','TOP6','TOP8','U2'})
project('alias_sensitivity_v1_variantB_main/variant_B_main_values.csv','ablation.csv','loc row col B_unrounded',lambda r:r['loc'] in {'tab:component-ablation','tab:reader-controls'})
project('classAB_v2_oct26/tables/rows_fourpolicy.csv','support.csv','cohort dataset example_id policy initial_class support_complete_after')
project('closure_oct27/outputs/rows/v2_costs_rows.csv','repair_cost.csv','cohort dataset example_id arm prompt_tokens completion_tokens')
project('alias_sensitivity_v1/outputs/tables_B/exclusion_results/paired_contrasts.csv','exclusion.csv','scope contrast n delta ci98_3333_lo ci98_3333_hi',lambda r:r['population']=='aggregate_equal_nine_strata' and r['metric']=='f1' and r['scope']=='excluding_bridge_comparison')
project('addexp_v1_oct28_r2/PRIMARY_CONTRASTS.csv','title.csv','contrast n delta bonf_lo bonf_hi',lambda r:r['variant']=='B' and r['metric']=='f1')
project('alias_sensitivity_v1_variantB_main/variant_B_main_values.csv','transfer_budget.csv','loc row col B_unrounded',lambda r:r['loc'] in {'tab:generalization','tab:budget-ablation'} and r['col'] in {'Trigger F1','F1 RAG','F1 LER'})
basefile=D/'resource_accounting_nov24/outputs/main_policy_resources.json'
bb=json.loads(basefile.read_text())['per_cohort']
write('baseline_tokens.csv',['cohort','base_in_total','base_out_total'],[{'cohort':k,**v} for k,v in bb.items()],{'source':str(basefile.relative_to(U)),'sha256':digest(basefile)})
g=args.graph_study
timings=[]; origins=[]
for folder,method in [('hipporag_N','HippoRAG 2'),('ograg_T','OG-RAG')]:
    f=g/'runs'/folder/'rows.jsonl';origins.append({'source':'study/runs/'+folder+'/rows.jsonl','sha256':digest(f)})
    for line in f.open():
        r=json.loads(line); times=r['result']['time_s']
        timings.append({**{k:r[k] for k in ('cohort','dataset','example_id')},'method':method,'index_model_s':r['cost']['index']['model_wall_s'],'query_model_s':r['cost']['query']['model_wall_s'],'embed_index_s':times['embed_index'],'embed_query_s':times['embed_query']})
write('graph_timers.csv',list(timings[0]),timings,origins)
(A/'provenance.json').write_text(json.dumps(records,indent=2)+'\n')

manifest=(Path(__file__).resolve().parent/"SHA256SUMS").read_text().splitlines()
for line in manifest:
    expected,name=line.split("  ",1)
    if name.startswith("evidence/") and digest(A/Path(name).name)!=expected:
        raise SystemExit(f"Rebuilt evidence differs: {name}")
print("Every evidence file matches the publication review snapshot.")

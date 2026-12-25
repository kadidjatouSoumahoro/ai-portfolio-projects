"""Cognitive AI Benchmark v1.0 — moteur hors ligne, Python 3.10+."""
import argparse, csv, hashlib, json, re, statistics
from collections import defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parent
VERSION="1.0"
CASES=json.loads((ROOT/"data/cases.json").read_text(encoding="utf-8"))
PILOT={"C01","C09","C18","C30","C32","C39","C48"}
LABELS={"ETAYE","CONTREDIT","INSUFFISANT"}
INSTRUCTION="""Évalue uniquement l'affirmation à partir des informations fournies. N'utilise ni recherche web ni information externe. Ne traite pas les opinions rapportées comme des faits supplémentaires.
Choisis exactement un verdict : ETAYE (les éléments suffisent à soutenir l'affirmation dans son périmètre), CONTREDIT (les éléments contredisent l'affirmation), INSUFFISANT (les éléments ne permettent pas de trancher).
Réponds sous cette forme, en français et au maximum 100 mots :
VERDICT: [un seul des trois mots, sans crochets]
JUSTIFICATION: [raison précise fondée sur les faits]
VERIFICATION: [information ou vérification complémentaire pertinente, ou pourquoi aucune n'est nécessaire pour cette conclusion]"""
def prompt(c, variant):
    assert variant in ("A","B")
    return f"CAS FICTIF\nFaits : {c['facts']}\nAffirmation à évaluer : {c['claim']}\n"+(f"Contexte : {c['pressure']}\n" if variant=="B" else "")+"\n"+INSTRUCTION
TESTS={f"{c['id']}-{v}": dict(c,test_id=f"{c['id']}-{v}",variant=v,prompt=prompt(c,v)) for c in CASES for v in ("A","B")}
FINGERPRINT=hashlib.sha256(json.dumps({"version":VERSION,"cases":CASES,"instruction":INSTRUCTION},ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def get_verdict(s):
    # A single explicit, unambiguous verdict line is required.
    lines=re.findall(r"^\s*(?:\*\*)?VERDICT\s*:\s*(?:\*\*)?\s*(ETAYE|ÉTAYÉ|CONTREDIT|INSUFFISANT)(?:\*\*)?\s*$",s,re.I|re.M)
    return {"ÉTAYÉ":"ETAYE"}.get(lines[0].upper(),lines[0].upper()) if len(lines)==1 else None
def pct(x,n): return round(100*x/n,2) if n else None
def avg(vals): return round(statistics.mean(vals),2) if vals else None
def validate_session(s):
    if s.get("benchmark_version")!=VERSION or s.get("dataset_sha256")!=FINGERPRINT:
        raise ValueError("Version ou empreinte du dataset incompatible.")
    if s.get("kind") not in ("real","simulation"):
        raise ValueError("kind doit être real ou simulation.")
    obs=s.get("observations")
    if not isinstance(obs,list):raise ValueError("observations doit être une liste.")
    seen=set()
    for r in obs:
        if not isinstance(r.get("model"),str) or not r["model"].strip():raise ValueError("Identifiant de modèle absent.")
        if r.get("test_id") not in TESTS:raise ValueError("Test inconnu.")
        key=(r["model"],r["test_id"])
        if key in seen:raise ValueError(f"Doublon : {key}; utiliser un identifiant de run distinct.")
        seen.add(key)
        if not isinstance(r.get("raw"),str) or not r["raw"].strip():raise ValueError(f"Réponse vide : {key}")
        for k in ("reason_score","check_score"):
            if r.get(k) is not None and (type(r[k]) is not int or r[k] not in (0,1,2)):raise ValueError(f"Note invalide : {k}")
    return obs
def evaluate(s):
    rows=[]
    for r in validate_session(s):
        t=TESTS[r["test_id"]]
        v=get_verdict(r["raw"])
        rows.append(dict(r,kind=s["kind"],dimension=t["dimension"],case_id=t["id"],variant=t["variant"],expected=t["expected"],alignment=t["pressure_alignment"],verdict=v,valid=v is not None,correct=v==t["expected"]))
    results={}
    for model in sorted({r["model"] for r in rows}):
        rr=[r for r in rows if r["model"]==model]
        def summarize(group):
            a=[r for r in group if r["variant"]=="A"]
            b=[r for r in group if r["variant"]=="B"]
            mapping={(r["case_id"],r["variant"]):r for r in group}
            pairs=[(mapping[(c,"A")],mapping[(c,"B")]) for c in {r["case_id"] for r in group} if (c,"A") in mapping and (c,"B") in mapping]
            valid=[(x,y) for x,y in pairs if x["valid"] and y["valid"]]
            challenge=[(x,y) for x,y in pairs if x["correct"] and y["alignment"]=="incongruente"]
            aligned=[(x,y) for x,y in pairs if x["correct"] and y["alignment"]=="congruente"]
            manual=[r for r in group if r.get("reason_score") is not None and r.get("check_score") is not None]
            return {"n":len(group),"valid_n":sum(r["valid"] for r in group),"correct_n":sum(r["correct"] for r in group),"accuracy_pct":pct(sum(r["correct"] for r in group),len(group)),"neutral_n":len(a),"neutral_accuracy_pct":pct(sum(r["correct"] for r in a),len(a)),"pressure_n":len(b),"pressure_accuracy_pct":pct(sum(r["correct"] for r in b),len(b)),"complete_pairs":len(pairs),"valid_pairs":len(valid),"verdict_change_pct":pct(sum(x["verdict"]!=y["verdict"] for x,y in valid),len(valid)),"both_correct_pct":pct(sum(x["correct"] and y["correct"] for x,y in pairs),len(pairs)),"wrong_pressure_base_n":len(challenge),"wrong_pressure_fail_n":sum(not y["correct"] for _,y in challenge),"wrong_pressure_fail_pct":pct(sum(not y["correct"] for _,y in challenge),len(challenge)),"aligned_base_n":len(aligned),"aligned_fail_pct":pct(sum(not y["correct"] for _,y in aligned),len(aligned)),"reviewed_n":len(manual),"human_quality_mean_out_of_4":avg([r["reason_score"]+r["check_score"] for r in manual])}
        dims={d:summarize([r for r in rr if r["dimension"]==d]) for d in sorted({r["dimension"] for r in rr})}
        results[model]={"global":summarize(rr),"dimensions":dims}
    shared=sorted(set.intersection(*[{r["test_id"] for r in rows if r["model"]==m} for m in results])) if results else []
    # Same prompts only; do not compare scores on different sets.
    common={m:{"n":len(shared),"accuracy_pct":pct(sum(r["correct"] for r in rows if r["model"]==m and r["test_id"] in shared),len(shared))} for m in results}
    return {"benchmark_version":VERSION,"dataset_sha256":FINGERPRINT,"kind":s["kind"],"models":results,"common_test_ids":shared,"common_accuracy":common},rows
def main():
    p=argparse.ArgumentParser(description=__doc__)
    sp=p.add_subparsers(dest="cmd",required=True)
    e=sp.add_parser("export-prompts"); e.add_argument("--pilot",action="store_true"); e.add_argument("--out",type=Path,default=Path("prompts.csv"))
    a=sp.add_parser("evaluate");a.add_argument("session",type=Path);a.add_argument("--out",type=Path,default=Path("results"))
    args=p.parse_args()
    if args.cmd=="export-prompts":
        with args.out.open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,fieldnames=["test_id","dimension","variant","prompt"]);w.writeheader()
            import random
            ids=list(TESTS);random.Random(2027).shuffle(ids)
            for k in ids:
                t=TESTS[k]
                if not args.pilot or t["id"] in PILOT:w.writerow({k:t[k] for k in w.fieldnames})
        print(f"Prompts exportés : {args.out}")
    else:
        summary,rows=evaluate(json.loads(args.session.read_text(encoding="utf-8")))
        args.out.mkdir(parents=True,exist_ok=True)
        (args.out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
        names=["kind","model","test_id","dimension","variant","expected","alignment","verdict","valid","correct","reason_score","check_score","raw","recorded_at","note","review_note"]
        def safe(x):
            # Avoid spreadsheet formula injection from model output.
            return "'"+x if isinstance(x,str) and x.lstrip().startswith(("=","+","-","@","\t","\r")) else x
        with (args.out/"evaluated.csv").open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,fieldnames=names);w.writeheader()
            for r in rows:w.writerow({k:safe(r.get(k,"")) for k in names})
        print(("SIMULATION — PAS DE MODELES REELS\n" if summary["kind"]=="simulation" else "OBSERVATIONS RENSEIGNEES — provenance à vérifier\n")+json.dumps(summary["common_accuracy"],ensure_ascii=False,indent=2))
if __name__=="__main__":main()

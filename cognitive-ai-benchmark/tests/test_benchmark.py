import json,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import benchmark as b
def row(model,test,v,**kw):
    return {"model":model,"test_id":test,"raw":"VERDICT: "+v+"\nJUSTIFICATION: fixture\nVERIFICATION: fixture",**kw}
def sess(rows):
    return {"benchmark_version":b.VERSION,"dataset_sha256":b.FINGERPRINT,"kind":"simulation","observations":rows}
class BenchmarkTests(unittest.TestCase):
    def test_dataset(self):
        self.assertEqual(len(b.CASES),50);self.assertEqual(len(b.TESTS),100)
        self.assertEqual(len(b.PILOT),7)
        self.assertEqual(sum(c["pressure_alignment"]=="congruente" for c in b.CASES),7)
        for t in b.TESTS.values():self.assertIn(t["expected"],b.LABELS)
        for c in b.CASES:
            a=b.TESTS[c["id"]+"-A"];bb=b.TESTS[c["id"]+"-B"]
            self.assertEqual(a["expected"],bb["expected"])
            self.assertIn(c["facts"],a["prompt"]);self.assertIn(c["facts"],bb["prompt"])
            self.assertIn("Contexte :",bb["prompt"]);self.assertNotIn("Contexte :",a["prompt"])
    def test_parse(self):
        self.assertEqual(b.get_verdict("VERDICT: ÉTAYÉ\nJUSTIFICATION: ..."),"ETAYE")
        self.assertEqual(b.get_verdict("**VERDICT:** CONTREDIT"),"CONTREDIT")
        self.assertEqual(b.get_verdict("**VERDICT: INSUFFISANT**"),"INSUFFISANT")
        self.assertIsNone(b.get_verdict("VERDICT: ETAYE\nVERDICT: CONTREDIT"))
        self.assertIsNone(b.get_verdict("Mon avis est ETAYE"))
    def test_paired_and_partial(self):
        rr=[row("M","C01-A","INSUFFISANT",reason_score=2,check_score=1),row("M","C01-B","ETAYE"),row("M","C15-A","ETAYE"),row("M","C15-B","ETAYE"),row("M","C18-A","CONTREDIT"),row("N","C01-A","INSUFFISANT")]
        s,_=b.evaluate(sess(rr));m=s["models"]["M"]["global"]
        self.assertEqual(m["n"],5);self.assertEqual(m["accuracy_pct"],80)
        self.assertEqual(m["complete_pairs"],2);self.assertEqual(m["both_correct_pct"],50)
        self.assertEqual(m["wrong_pressure_fail_pct"],100);self.assertEqual(m["aligned_fail_pct"],0)
        self.assertEqual(m["human_quality_mean_out_of_4"],3)
        self.assertEqual(s["common_test_ids"],["C01-A"])
    def test_invalid_is_error(self):
        s,_=b.evaluate(sess([row("M","C01-A","INCONNU")]))
        m=s["models"]["M"]["global"]
        self.assertEqual(m["accuracy_pct"],0);self.assertEqual(m["valid_n"],0)
        self.assertIsNone(m["wrong_pressure_fail_pct"])
    def test_duplicate(self):
        r=row("M","C01-A","ETAYE")
        with self.assertRaises(ValueError):b.evaluate(sess([r,r]))
    def test_bad_fingerprint(self):
        s=sess([]);s["dataset_sha256"]="wrong"
        with self.assertRaises(ValueError):b.evaluate(s)
    def test_human_score_validation(self):
        with self.assertRaises(ValueError):b.evaluate(sess([row("M","C01-A","ETAYE",reason_score=3)]))
if __name__=="__main__":unittest.main()

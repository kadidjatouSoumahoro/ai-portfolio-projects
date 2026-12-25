from pathlib import Path
import json
from benchmark import TESTS,FINGERPRINT,PILOT
root=Path(__file__).resolve().parent
html=(root/"dashboard.template.html").read_text(encoding="utf-8").replace("__TESTS__",json.dumps(list(TESTS.values()),ensure_ascii=False).replace("</","<\\/")).replace("__HASH__",json.dumps(FINGERPRINT)).replace("__PILOT__",json.dumps(sorted(PILOT)))
(root/"Cognitive_AI_Benchmark.html").write_text(html,encoding="utf-8")

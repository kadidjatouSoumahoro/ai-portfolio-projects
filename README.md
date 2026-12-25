# Kadidjatou Soumahoro | AI safety and risk portfolio

Personal, AI-assisted learning projects exploring responsible AI evaluation and organisational resilience. This repository contains independent prototypes, not production systems or employer data.

| Project | Question | Open locally |
|---|---|---|
| AI Blackout | How might a fictional organisation continue operating after an AI outage? | `ai-blackout/index.html` |
| Cognitive AI Benchmark | Do LLM verdicts remain grounded when prompts contain social or cognitive pressure? | `cognitive-ai-benchmark/Cognitive_AI_Benchmark.html` |

Both browser demos work locally without an API key. The benchmark includes 50 fictional cases, 100 paired prompts, an offline Python evaluator, and synthetic example responses. No real model performance results are claimed.

Portfolio: https://kadi-soumahoro-portfolio.brownape16384.chatgpt.site

## Reproduce the benchmark checks

```bash
cd cognitive-ai-benchmark
python3 -m unittest discover -s tests -p test_benchmark.py -v
node tests/test_dashboard_core.js
```

See the benchmark README for experimental protocol, evaluation criteria and limitations.

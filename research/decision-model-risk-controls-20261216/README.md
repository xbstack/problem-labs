# Decision model risk and application-policy controls / 决策模型风险与应用策略对照

XBSTACK independent technical research, 2026-12-16.

## Reproduce

Python 3.10+ standard library only. No API key, model weights, GPU, network calls, customer data or paid service.

```sh
python3 research_controls_v2.py
python3 policy_controls_v4.py
```

The scripts overwrite their respective JSON outputs beside the scripts. Run without Python's -O flag (assertions must be enabled). The original baseline deliberately contains incomplete fixture-context and numeric validation to demonstrate failures. Do not deploy either toy policy as a production access-control system.

## Observed results

| Constructed example | Result |
|---|---|
| 1,000 identical decisions / 866 correct | Brier A 0.09346, B 0.13142 |
| 0.90 confidence threshold | A 700 accepted / 34 errors; B 1,000 accepted / 134 errors |
| 15 checks, each 98% correct | joint success 98% shared failures; 70% disjoint failures; 73.86% theoretical independent |
| 10,000 requests, 1% risk, sensitivity 95%, specificity 99% | 95 TP, 5 FN, 99 FP, 9,801 TN; alert precision 48.97% |
| 2,000 shared input tokens; 12 questions of 50 tokens | 24,600 versus 2,600 input tokens; illustrative charges $0.00246 vs $0.00026 at $0.10/million |
| Application controls | 36/36: original 20, 6 malformed context, 8 further positive/negative cases, 2 extreme integers |

The six context cases were accepted by the baseline; the two extreme integers raised OverflowError before range-first validation. The revised fixtures deny or review these cases. Positive cases still pass. Results are deterministic constructions, not model outputs, GPU benchmarks, measured vendor costs or proof of production authorization, concurrent execution or replay safety.

- research_controls_v2.py: constructs all mathematical inputs and preserves the deliberately incomplete original 20-case baseline.
- policy_controls_v4.py: uses the original fixtures, records before/after outcomes and verifies 36 synthetic cases.
- research-results-v2.json, policy-controls-v4-result.json: original local Mac execution outputs.
- nvfp4-pinned-verification.json: HTTP receipts and SHA-256 of vendor metadata, not copies of vendor content or weight files.
- SHA256SUMS: hashes for the above original files; reruns change environment metadata in JSON. Verify before running if checking original snapshots.

## 中文复现说明

两条命令均只使用 Python 标准库。所有输入由脚本确定性构造，不包含真实业务、客户数据、商业模型推理或 GPU 测试。第一份代码刻意保留原始不完整策略供对照，第二份展示显式可信上下文与数值范围优先检查；身份、资源状态、允许列表、幂等与事务仍须由真实执行器独立验证。36项断言通过不代表生产安全。公开材料用于复核文章的算例、反例及限定结论，不能据此排名 Gemini 与 Nemotron。

## Source boundary

- [Google Gemini Decision 2 launch](https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-decision-2/)
- [NVIDIA BF16 model card, fixed initial revision](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16/tree/23d5cfcfa6df559b92b1d4be81c7d980055f829e)
- [NVIDIA NVFP4 README, fixed revision](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-NVFP4/raw/ef1a265d1bb1cf78685ef48cf249a9e3e0b28535/README.md)
- [Artificial Analysis decision index methodology](https://artificialanalysis.ai/methodology/decision-index)

Original code is covered by this repository's MIT license; upstream documents and models retain their own licenses. No vendor weights, code or images are redistributed.

Project: https://www.xbstack.com/

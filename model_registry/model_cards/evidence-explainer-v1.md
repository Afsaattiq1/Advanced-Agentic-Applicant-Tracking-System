# Model Card: evidence-explainer-v1

- **Model ID:** `evidence-explainer-v1`
- **Model Key:** `ats/evidence-explainer`
- **Task:** Evidence-Grounded Explanation (`explanation`)
- **Version / Revision:** `1.0.0`
- **Licence:** `MIT`
- **Owner:** Agents & Compliance Team
- **Cost:** Local CPU ($0)
- **Latency:** < 8ms per candidate

## Intended Use
Generating inspectable criterion-by-criterion candidate explanations gated by stored evidence span verification.

## Prohibited / Unsupported Use
Generating ungrounded claims or automated rejection rationales.

## Known Limits
Cannot paraphrase beyond stored evidence spans; missing criteria remain explicit gaps.

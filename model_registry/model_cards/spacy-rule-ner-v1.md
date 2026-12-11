# Model Card: spacy-rule-ner-v1

- **Model ID:** `spacy-rule-ner-v1`
- **Model Key:** `ats/spacy-rule-ner`
- **Task:** Field & Skill Extraction (`ner`)
- **Version / Revision:** `1.0.0`
- **Licence:** `MIT`
- **Owner:** Ingestion & NLP Team
- **Cost:** Local CPU ($0)
- **Latency:** < 15ms per resume

## Intended Use
Structured section detection, field extraction, and ESCO/custom skill normalization with exact character-offset provenance.

## Prohibited / Unsupported Use
Inferring unlisted skills, dates, or protected attributes.

## Known Limits
Unrecognized emerging skill phrases remain explicitly marked unresolved rather than guessed.

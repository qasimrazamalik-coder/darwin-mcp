---
name: darwin-compare
description: Compare reviewed baseline and candidate timing reports with DARWIN. Use for paired local benchmark evidence; never use to execute arbitrary programs or certify measurement provenance.
---
Confirm the supplied report and comparable trial protocol. Run `python -m darwin_compare REPORT.json` with the file as a separate argument. Report the verdict, sample size, median ratio, practical threshold and limits. Treat blocked and inconclusive results as non-promotable. Confirm the real benchmark manifests externally before presenting synthetic results as evidence.

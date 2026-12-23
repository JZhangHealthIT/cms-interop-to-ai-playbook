**Jan 1, 2027: CMS-0057-F's API deadline lands, and most summaries skip the operational details.**

The attached graphic maps the 4 mandated payer APIs to the standards behind them. CMS-1848-F (ACO FHIR quality) and HTI-5 are companion rules on the same timeline.

**Plain-English version:** A member switches plans and needs a knee MRI. Four APIs touch that one journey. Three details are easy to miss:

- **Consent differs by API.** Provider Access is **opt-out** (attributed providers get data unless the patient declines). Payer-to-Payer is **opt-in**: offer within 1 week, then a 5-year history delivered within 1 day.
- **Data gets stripped out.** Drug PAs are excluded across the APIs. Provider Access also drops provider remittances and cost-sharing. Payer-to-Payer additionally excludes denied PAs.
- **Required isn't the same as recommended.** The mandated baseline is FHIR R4, US Core, and Bulk Data. The Da Vinci IGs (CRD/DTR/PAS) are recommended, not required. Payers will still diverge in practice.

Why it matters for AI: models do far better on structured, standards-based data than on faxes and PDFs. These rails are what make that data available and auditable.

**Primary references:**
- CMS-0057-F Fact Sheet: https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-prior-authorization-final-rule-cms-0057-f
- HL7 FHIR R4: https://hl7.org/fhir/R4/
- HL7 Da Vinci IGs: https://confluence.hl7.org/display/DVP

**Deep-dive (matrix + case study):**
https://github.com/JZhangHealthIT/cms-interop-to-ai-playbook/tree/main/labs/01_standards_matrix

Upcoming parts will add free, runnable Docker HAPI FHIR + DuckDB examples on synthetic data.

If you work on payer, provider, or interoperability teams: what did I get wrong, and what's your biggest 2027 implementation bottleneck?

#CMS0057F #FHIR #HealthcareInterop #PriorAuthorization

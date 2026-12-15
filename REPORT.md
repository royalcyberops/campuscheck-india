# Fake Institution Detector
## Multi-Signal Verification of Educational Institutions

Built by Team 023.

### Research question

Can public evidence identify risky Indian admissions offers while limiting false accusations? The majority baseline missed every warning. Class weighting recovered the six warnings at the cost of 118 false alarms. These preliminary results require manual review before publication.

### System design

```mermaid
flowchart LR
    A[Name, host or AISHE code] --> B[FastAPI identity matching]
    C[UGC and AISHE snapshots] --> B
    B --> D[Recognition, approval, identity and affiliation]
    E[Year, programme, QR and offer] --> F[Six supporting checks]
    B --> F
    D --> G[Verdict rules]
    F --> G
    G --> H[Evidence and manual checklist]
    C --> I[Labelled CSV and SQLite]
    I --> J[Grouped model evaluation]
```

Exact matches use normalized names or registered hosts with optional www. RapidFuzz suggestions require 88% similarity and have no decision weight. Programme matching uses named aliases and academic years. A unique UGC listing supports Genuine at institution level. The college demonstration requires matching approval and affiliation. An unambiguous UGC warning can trigger Likely Fake. One weak failure gives Unverified. Website and offer-text failures together trigger a warning about that offer. Multiple issues within either category count once. The assumption that these two categories are independent needs empirical validation, particularly when both come from the same advertisement.

The supporting score sums passes (+1), failures (−1) and unknowns (0) across NAAC, NBA, NIRF, website, document and admission checks. It describes available evidence. The decision rules operate independently of the score. Checking physical presence remains a manual task.

### Data and experiment

The export contains 1,307 UGC directory rows, one AICTE-approved college and 32 warning entries. Labels describe published records. Shared names may occur at different addresses. The AISHE 2022–23 directories supply identity evidence for universities, colleges and standalone institutions. The wider AISHE population has no automatic genuine label. Programme coverage is limited to nine courses at Jain College of Engineering for 2026–27. The accreditation sample covers MITE and the ranking sample includes 28 NIRF university rows.

The first of five stratified folds grouped by normalized name, seed 23, held out 268 rows. Three-fold grouped cross-validation selected parameters by macro F1 on 1,072 training rows. UGC and AICTE supplied labels and were excluded as predictors. The remaining features encode pass, fail and unknown as 1, −1 and 0. Both classes use the same name and state lookup. Each trained model uses inverse class frequency weights. This split was also used during development, so an independent sample is needed for final validation.

| Method | Genuine precision | Genuine recall | Genuine F1 | Fake precision | Fake recall | Fake F1 |
|---|---:|---:|---:|---:|---:|---:|
| Always genuine | 97.76% | 100% | 98.87% | Undefined | 0% | 0% |
| Logistic regression | 100% | 54.96% | 70.94% | 4.84% | 100% | 9.23% |
| Random forest | 100% | 54.96% | 70.94% | 4.84% | 100% | 9.23% |
| Support vector machine | 100% | 54.96% | 70.94% | 4.84% | 100% | 9.23% |

The three weighted classifiers flagged 124 institutions each. Only six were registry warnings. Accuracy was 55.97% compared with the majority baseline's 97.76%. The JSON uses zero for undefined precision and records a separate flag. The research dashboard groups identical test rows across models for manual review. The app uses deterministic rules. The model experiment does not measure the accuracy of the live verdicts.

### Signal coverage and impact

UGC outcomes were available for 268 held-out rows, AISHE for 144 and NIRF for three. The other eight families had zero measured outcomes in this split. The UGC association follows directly from labelling. The remaining evidence is too sparse to estimate independent fraud-detection performance by family. Collecting verified programme, website and admission evidence for both classes is necessary for a meaningful comparison. Future evaluation should separately measure abstentions, false warnings and offer impersonation.

A family can review sources and take a checklist to campus. An old directory link, an email mismatch or a phrase quoted in a warning can mislead a user. A recognised university may be impersonated. Verify the specific office, address, course and payment recipient independently. No student outcome or field impact has been measured.

### Sources

1. UGC, [directory](https://www.ugc.gov.in/universitydetails/university?type=MuOh4z0uqRaY2k8Ag10I0g==) and [February 2026 warnings](https://www.ugc.gov.in/universitydetails/Fakeuniversity).
2. AISHE, 2022–23 directories linked in [the reproduction guide](README.md).
3. AICTE, [approval response](https://approvalstatus.aicte.gov.in/api/getInstituteDetails/MS1MODhPNklS) and [college-hosted EoA](https://www.jce.ac.in/docu/EOAReport202627.PDF).
4. VTU, [2026–27 affiliation notification](https://jce.ac.in/docu/vtu_aff_2026.pdf), college-hosted copy.
5. MITE, [accreditation disclosure and certificates](https://mite.ac.in/wp-content/uploads/2025/05/NBA-and-NAAC-Mandatory-disclosure-01-May-2025.pdf).
6. Ministry of Education, [NIRF 2025 university rankings](https://www.nirfindia.org/Rankings/2025/UniversityRanking.html).

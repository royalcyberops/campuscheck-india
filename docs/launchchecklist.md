# Launch checklist

- [ ] Obtain explicit approval for the final local release. The existing private repository has personal information in history. Preserve it privately and use clean history for the public release. Confirm the repository name and deployment root before changing either.
- [ ] Verify data redistribution terms and review the release archive for private content.
- [ ] Capture docs/screenshot.png using the README instructions.
- [x] Check that the [demo](https://fake-institution-detector.vercel.app/) loads. Repeat after deploying the new build.
- [x] Verify the CLI example locally.
- [ ] Confirm the hosted test matrix passes and add the CI status badge.
- [ ] Set the homepage to the demo. Use the description “Verify whether an Indian college/university is genuine — 11 checks (UGC, AICTE, AISHE, domain, documents), one verdict with evidence.”
- [ ] Add topics india, education, fraud-detection, osint, verification, fastapi, python, open-data.
- [ ] Open the three issues below and apply the indicated labels.
- [ ] Open the GitHub profile, select **Customize your pins**, choose **Repositories**, select **fake-institution-detector**, then **Save pins**.

## Issue drafts

### Add NAAC grade check

Labels — enhancement, good first issue

Extend the sample with a dated record from the [NAAC portal](https://www.naac.gov.in/). Show the institution identifier, grade, cycle, validity period and source. Tests must cover a current grade, an expired cycle and an ambiguous match. Missing evidence stays unknown.

### Affiliation adapter: Karnataka universities

Label — enhancement

Use public affiliation orders from [VTU](https://vtu.ac.in/) and a second Karnataka university. Match college code, intake and programme. Display the order URL and date. Include matching, wrong-year and missing-order fixtures. Never generalize one course to all courses.

### Hindi/Kannada UI translations

Labels — enhancement, good first issue

Move the search form, validation text, evidence labels and disclaimer into a language catalogue. Offer English, Hindi and Kannada. Preserve the current search on language changes, fall back to English for missing strings and verify each verdict on a narrow screen.

## LinkedIn draft

Before paying admission fees, how do you check whether the college and the offer are genuine? I built a tool with Team 023 that brings public registry evidence and offer checks into one report. Try Mangalore University, then inspect the sources behind the verdict. Coverage is limited, so confirm with the regulator and university before paying. Feedback on missing records is welcome.

https://fake-institution-detector.vercel.app/

## Reddit draft for r/Indian_Academia

**How do you verify a college before paying an admission fee?**

I’m part of Team 023. We built a checker for Indian institutions that shows the public sources behind each result. It requires an account. Try a public institution name and leave personal details out. Some records are historical and programme coverage is limited. An unknown result means more evidence is needed. Which official sources have helped you verify affiliation?

https://fake-institution-detector.vercel.app/

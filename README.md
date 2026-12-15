# Fake Institution Detector

Check whether an Indian college or university is genuine before you pay fees — 11 independent verification checks, one verdict with evidence.

[![MIT license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![Python 3.11 and 3.12](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
[CI configuration](.github/workflows/ci.yml)
<!-- Add the GitHub Actions status badge after the first hosted run. -->

[Open the live demo](https://fake-institution-detector.vercel.app/) · Sign in or create an account. The hosted version may differ from this local release.

## Screenshot

<!-- TODO: Add ![Two verification verdict cards](docs/screenshot.png) after capture. -->
Open two signed-in windows. Search for Global Human Peace University (Likely Fake) and Mangalore University (Genuine) with all optional fields blank. Place the verdict cards side by side if possible. Include the explanations and counts, crop out account details and save the image as `docs/screenshot.png`. Replace this instruction with the image above.

## Try it in 10 seconds

| Enter only this name | Expected verdict |
|---|---|
| Mangalore University | Genuine |
| Global Human Peace University | Likely Fake |
| St. Philomena College Puttur | Genuine |

## How it works

| Family | Evidence source and question | Weight |
|---|---|---|
| UGC lists | Does the university directory, autonomous college list or warning notice identify this institution? | Decisive on a clear match |
| AICTE | Does the approval order cover the programme and intake? | Decisive with matching affiliation |
| AISHE | Do the survey code and campus agree? | Supporting |
| NAAC | Does the sample disclosure show a current grade? | Supporting |
| NBA | Does accreditation cover this programme? | Supporting |
| NIRF | Does the 2025 ranking sample include the institution? | Supporting |
| Affiliation | Does the VTU order cover this intake? | Decisive with matching approval |
| Website | Do the directory host, email, TLS and RDAP or WHOIS evidence agree? | Supporting |
| Physical presence | Can you confirm the campus address independently? | Manual |
| Documents | Does the decoded QR match the sample AICTE order? | Supporting |
| Admission red flags | Does the submitted wording promise a degree or pressure you to pay? | Supporting |

[Read the evidence rules](docs/how-it-works.md). The families share some sources. Eleven checks do not imply eleven independent votes.

## Verdict rules

- **Genuine** means a clear UGC recognition or current autonomy match, or a matching approval and affiliation pair. Check the specific offer separately.
- **Likely Fake** requires one decisive registry warning or two independent failing families (website and admission wording). In the second case the warning concerns the offer. Multiple domain problems count only once.
- **Unverified** covers missing or conflicting evidence and single supporting warnings. A missing record alone never establishes fraud.

## Run locally

Use Python 3.11 or 3.12. From the project root in a macOS or Linux terminal run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

In Windows PowerShell replace the first two lines with `py -3.12 -m venv .venv` and `.\.venv\Scripts\Activate.ps1`. Open http://127.0.0.1:8765 in a browser and create a local account. Press Ctrl+C in the terminal to stop. Local accounts and reports use SQLite. Keep the database private.

## CLI

In an activated terminal run

```sh
python cli.py "Mangalore University"
python cli.py "Global Human Peace University" --json
python cli.py "Jain College of Engineering" --programme CSE --year 2026
python cli.py --help
```

The first command starts with

```text
Genuine
Passed 2 | Failed 0 | Unknown 9
PASS | UGC recognition and warnings | Mangalore University · Karnataka · State · 2(f) & 12B No exact match in the February list. Absence alone cannot confirm recognition.
```

Each remaining family gets one evidence line. Supply optional claims with `--website`, `--email` and `--founded`. The CLI defaults to offline evidence. Add `--live` for registered hosts. Exit codes are 0 Genuine, 1 Likely Fake, 2 Unverified and 3 invalid input.

## Data

[Data guide](data/README.md) covers sources, dates and refresh commands. The February 2026 UGC warning edition contains 32 entries fetched on 13 December 2026. The autonomy snapshot was fetched on 14 December. These are bundled records, so check the latest regulator notices before acting.

## Known limitations

- IIPM alone is ambiguous. Select Indian Institute of Planning and Management, New Delhi for the 2019 UGC notice. The notice is separate from the 32 names. Overlapping registry identities need address confirmation.
- Any valid website suffix is accepted. A non-academic claimed suffix or free email can lower confidence even for legitimate offices. Live checks run only on matched hosts. An unavailable lookup is unknown unless other evidence already establishes a mismatch.
- Form details stay out of URLs. Reloading clears them. Saved reports omit raw offer text, email and QR uploads. Evidence may still contain submitted details.
- Founding years must fall between 1800 and the current year. A valid year does not prove a founding date.
- AICTE and affiliation examples cover Jain College of Engineering, Belagavi. NAAC and NBA examples cover MITE. NIRF includes 28 selected rows. AISHE coverage is historical. Confirm physical presence manually.

## Roadmap

- [ ] Expand NAAC grade verification
- [ ] Add affiliation adapters for more states
- [ ] Translate the interface into Hindi and Kannada
- [ ] Create a browser extension
- [ ] Document a public API

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and look for [good first issues](https://github.com/royalcyberops/fake-institution-detector/labels/good%20first%20issue).

## Disclaimer

This is a verification aid, not a legal ruling. Always confirm with UGC, AICTE and the affiliating university before paying fees.

Built by Team 023.

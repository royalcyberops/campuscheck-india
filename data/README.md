# Public records and provenance

Dates below come from the bundled snapshots and the original project notes. No fresh regulator download was made for this release.

| File | Source | Fetched |
|---|---|---|
| registries/warnings.csv and ugc-fake-universities.json | [UGC warning table](https://www.ugc.gov.in/universitydetails/Fakeuniversity), February 2026 edition, 32 rows | 2026-12-13 |
| registries/ugc.csv | [UGC directory](https://www.ugc.gov.in/universitydetails/Getuniversity_details?unitypeID=0) | 2026-12-13 |
| registries/aishe.csv | [AISHE universities](https://unnatbharatabhiyan.gov.in/public/uploads/aishe_codes/University%20Institution%20AISHE%20Code.pdf) | 2026-12-13 |
| registries/institutes.csv | [Colleges](https://unnatbharatabhiyan.gov.in/public/uploads/aishe_codes/College%20Institution%20AISHE%20Code.pdf) and [standalone institutes](https://unnatbharatabhiyan.gov.in/public/uploads/aishe_codes/Standalone%20Institution%20AISHE%20Code.pdf) | 2026-12-13 |
| registries/autonomy.csv | [UGC autonomous college periods](https://www.ugc.gov.in/colleges/Autonomous_Colleges_list) | 2026-12-14 |
| registries/nirf.csv | [NIRF university rankings](https://www.nirfindia.org/Rankings/2025/UniversityRanking.html), 28 selected entries | 2026-12-13 per original bundle notes |
| labelled_set.csv | UGC directory, warnings and [AICTE](https://approvalstatus.aicte.gov.in/api/getInstituteDetails/MS1MODhPNklS) with survey and ranking features | 2026-12-13 inputs |
| evaluation.json | Derived from labelled_set.csv by evaluate.py | 2026-12-13 inputs, no independent fetch |

The warning table contains repeated names in different states. Preserve the rows and compare addresses in the CSV. Never count duplicate names as independent warnings.

## Refresh from the project root

Download the public documents linked above on the import day. Review their edition, column order and dates first. Use the activated development environment and local copies named as below.

```sh
python import_snapshot.py warnings.html universities.json university.pdf
python import_directory.py college.pdf standalone.pdf
python import_autonomy.py autonomous.html
python scripts/refresh_data.py
python export_labels.py
python evaluate.py
python -m pytest -q
```

The refresh script only exports reviewed CSV rows. It keeps their fetch dates. If the warning edition changes, review the count, labels and tests together. Manually check ranking rows by code, rank and score. Verify the programme evidence URLs in app/checks/programmes.py. Update this inventory, review the diff for personal contacts and restart the app. Keep raw downloads outside Git.

The code uses MIT. Government records retain their original source terms. Attribution does not grant redistribution rights. Check each publisher’s reuse conditions before public release.

# From a name to evidence

1. The web route and CLI both call `verify` in `app/main.py`. It resolves a name, public host or AISHE code against cached public rows. Suggestions help choose a campus and cannot change the decision.
2. `app/verdict.py` checks recognition and warning conflicts. A warning without a competing identity is decisive. The [2019 UGC notice](https://www.ugc.gov.in/pdfnews/5479582_IIPM-AMPC-English.pdf) concerns one New Delhi institution. Typing only IIPM offers choices.
3. `app/assessment.py` combines UGC evidence into one family and adds course, affiliation and offer checks. It counts each family once. A QR that repeats the approval order contributes no independent vote.
4. `app/checks/domain.py` runs TLS and registration concurrently with a shared five-second response deadline. Slow resolver work can finish in the background. Eight slots bound outstanding jobs. Unmatched submitted websites are compared locally. The CLI needs --live to enable network checks.
5. `app/checks/claims.py` groups email, suffix, lookalike and domain evidence. A Gmail address plus a mismatched site remains one family. A separate failure from a phrase such as “guaranteed degree” can flag the offer. Read the message in context before drawing conclusions.

The score summarizes six supporting checks. It does not drive the verdict. See [the original study](../REPORT.md) for the separate experiment. The model metrics do not measure live verdict accuracy.

The local web app uses SQLite. Vercel deployments require private Blob storage for accounts. Leave administration disabled unless a verified account has been set up. Never publish the local databases.

def decide(recognition, warning, identity, conflict=False):
    if warning["status"] == "fail":
        if conflict or recognition["status"] == "pass" or identity["status"] == "pass":
            return "Unverified", "The name overlaps multiple records. Confirm the address in the UGC notice."
        return "Likely Fake", "This name appears on the UGC warning list. Compare the listed address with the institution."
    if recognition["status"] == "pass":
        return "Genuine", "The institution matches a UGC university record. Programme approval requires a separate check."
    # Domain and survey signals alone cannot establish recognition or fraud.
    return "Unverified", "A unique UGC match is needed. Try the full registered name or official website."

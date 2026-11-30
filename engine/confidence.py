def confidence_and_decision(filters, text, candidate_count, previous_filters=None):
    weights = {"category": .35, "colour": .15, "size": .15, "budget": .20, "brand": .15}
    completeness = sum(w for k, w in weights.items() if filters.get(k) is not None)
    if not filters.get("category"):
        completeness *= .55
    if len(text.split()) < 2:
        completeness *= .6

    # Candidate ambiguity lowers commitment confidence.
    if candidate_count == 0:
        candidate_factor = 0.0
    elif candidate_count == 1:
        candidate_factor = 1.0
    elif candidate_count <= 3:
        candidate_factor = .82
    else:
        candidate_factor = .65

    # A new/changed constraint means the current result must be refreshed.
    changed = previous_filters is not None and filters != previous_filters
    score = round(completeness * candidate_factor, 2)

    if not filters.get("category"):
        decision = "WAIT"
    elif candidate_count == 0:
        decision = "NO_MATCH"
    elif score >= .78 and all(filters.get(k) is not None for k in ["category", "size", "budget"]):
        decision = "READY_FOR_VALIDATION"
    else:
        decision = "EARLY_SEARCH"
    return score, decision, changed

def validate_and_select(results, filters, searcher):
    if results.empty:
        return None, "No matching products were found."

    valid = []
    for _, row in results.iterrows():
        if searcher.exact_match(row, filters):
            valid.append(row)

    if not valid:
        return None, "Candidates failed final constraint validation."

    # Only commit automatically when all explicit filters match and the
    # leading candidate is unique on the requested attributes.
    if len(valid) == 1:
        return valid[0].to_dict(), "Unique exact match."
    return None, f"{len(valid)} valid products remain; more information is needed."

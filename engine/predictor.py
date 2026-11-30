import re

COLORS = {
    "black": ["black", "kala", "kaala"],
    "white": ["white", "safed", "off white"],
    "red": ["red", "lal"],
    "blue": ["blue", "neela", " नीला"],
    "green": ["green", "hara"],
    "grey": ["grey", "gray"],
    "pink": ["pink", "gulabi"],
    "yellow": ["yellow", "peela"],
    "brown": ["brown", "bhura"],
    "purple": ["purple", "baingani"],
}

CATEGORY_ALIASES = {
    "running shoes": ["running shoes", "run shoes", "running shoe", "runners"],
    "shoes": ["shoes", "shoe", "sneakers", "sneaker", "jute", "जूते"],
    "tshirt": ["tshirt", "t-shirt", "tee", "tees"],
    "shirt": ["shirt", "shirts"],
    "jeans": ["jeans", "denim"],
    "watch": ["watch", "watches", "smartwatch", "smart watch"],
    "headphones": ["headphones", "headphone", "earphones", "earbuds"],
    "mobile": ["mobile", "phone", "smartphone"],
    "laptop": ["laptop", "notebook"],
    "bag": ["bag", "backpack", "rucksack"],
}

BRANDS = ["nike", "adidas", "puma", "reebok", "campus", "asian",
          "apple", "samsung", "oneplus", "boat", "sony", "hp", "dell",
          "lenovo", "levis", "zara", "hrx", "wildcraft"]

CORRECTION_MARKERS = [
    r"\bno\s+wait\b", r"\bwait\b", r"\bactually\b", r"\binstead\b",
    r"\bsorry\b", r"\bi\s+mean\b", r"\bchange\s+that\b", r"\bnahi\b",
    r"\bnahin\b", r"\bmatlab\b"
]

def _last_correction_segment(text: str) -> str:
    """Return the latest segment after the most recent correction marker."""
    matches = []
    for marker in CORRECTION_MARKERS:
        for m in re.finditer(marker, text, flags=re.I):
            matches.append(m.end())
    return text[max(matches):] if matches else text

def _latest_value(text, aliases):
    found = []
    for canonical, words in aliases.items():
        for word in words:
            m = re.search(r"(?<!\w)" + re.escape(word) + r"(?!\w)", text, re.I)
            if m:
                # Prefer the latest ending mention; for overlapping aliases such as
                # "running shoes" and "shoes", prefer the longer phrase.
                found.append((m.end(), len(word), m.start(), canonical))
    return max(found)[3] if found else None

def extract_filters(text: str) -> dict:
    """
    Extract the latest active values. Corrections supersede earlier values,
    while constraints not mentioned after a correction remain active.
    """
    text = text.lower()
    filters = {k: None for k in ["category", "colour", "size", "budget", "brand"]}

    # Parse all content first; then selectively replace values found after corrections.
    all_category = _latest_value(text, CATEGORY_ALIASES)
    all_colour = _latest_value(text, COLORS)
    all_brand = next((b for b in sorted(BRANDS, key=len, reverse=True)
                      if re.search(r"(?<!\w)" + re.escape(b) + r"(?!\w)", text)), None)

    # A correction segment can explicitly replace a field. If it contains no
    # value for a field, preserve the earlier value.
    correction_segment = _last_correction_segment(text)
    for key, val in [("category", all_category), ("colour", all_colour), ("brand", all_brand)]:
        local = _latest_value(correction_segment, CATEGORY_ALIASES if key == "category"
                              else COLORS) if key != "brand" else next(
            (b for b in sorted(BRANDS, key=len, reverse=True)
             if re.search(r"(?<!\w)" + re.escape(b) + r"(?!\w)", correction_segment)), None)
        if local:
            filters[key] = local
        else:
            filters[key] = val

    # Size: use the last explicit size mention, or a number near "size".
    size_matches = list(re.finditer(r"\bsize\s*(\d{1,3})\b", text))
    if size_matches:
        filters["size"] = int(size_matches[-1].group(1))

    # Budget: recognize under/below/less than/within/max/up to and ₹/Rs.
    budget_patterns = [
        r"(?:under|below|less than|within|maximum|max|up to)\s*₹?\s*(\d{2,7})",
        r"₹\s*(\d{2,7})",
        r"\brs\.?\s*(\d{2,7})",
    ]
    budgets = []
    for pattern in budget_patterns:
        budgets.extend((m.start(), int(m.group(1))) for m in re.finditer(pattern, text))
    if budgets:
        filters["budget"] = max(budgets)[1]

    return filters

def prediction_confidence(filters: dict, text: str) -> float:
    """Heuristic completeness/clarity score, not a calibrated probability."""
    weights = {"category": .35, "colour": .15, "size": .15, "budget": .20, "brand": .15}
    score = sum(w for k, w in weights.items() if filters.get(k) is not None)
    if len(text.split()) < 2:
        score *= .55
    if filters.get("category") is None:
        score *= .65
    return round(min(score, 1.0), 2)

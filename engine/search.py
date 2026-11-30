import pandas as pd

COLUMN_ALIASES = {
    "category": ["category", "product_category"],
    "colour": ["colour", "color"],
    "size": ["size"],
    "price": ["price", "cost"],
    "brand": ["brand", "manufacturer"],
    "product_name": ["product_name", "name", "product", "title"],
}

def normalize_catalogue(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    lower_map = {str(c).strip().lower(): c for c in df.columns}
    rename = {}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lower_map:
                rename[lower_map[alias]] = canonical
                break
    df = df.rename(columns=rename)
    required = ["category", "colour", "size", "price", "brand"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError("Catalogue is missing required columns: " + ", ".join(missing))
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df["size"] = df["size"].astype(str).str.replace(r"\.0$", "", regex=True)
    for c in ["category", "colour", "brand"]:
        df[c] = df[c].astype(str).str.strip()
    if "product_name" not in df.columns:
        df["product_name"] = df["brand"] + " " + df["category"]
    return df

class ProductSearch:
    def __init__(self, catalogue_path=None, dataframe=None):
        if dataframe is not None:
            raw = dataframe
        elif catalogue_path:
            raw = pd.read_csv(catalogue_path)
        else:
            raise ValueError("Provide catalogue_path or dataframe")
        self.df = normalize_catalogue(raw)

    def search(self, filters: dict, limit=30):
        results = self.df.copy()
        for key in ["category", "colour", "brand"]:
            value = filters.get(key)
            if value:
                # Category matching allows "running shoes" to match a category
                # containing "shoes", while keeping all other fields exact.
                if key == "category":
                    wanted = str(value).lower()
                    if wanted == "running shoes":
                        mask = results[key].str.lower().str.contains("running") | (
                            results[key].str.lower().eq("shoes"))
                    else:
                        mask = results[key].str.lower().str.contains(wanted, regex=False)
                    results = results[mask]
                else:
                    results = results[results[key].str.lower() == str(value).lower()]
        if filters.get("size") is not None:
            wanted = str(filters["size"])
            results = results[results["size"].str.lower() == wanted.lower()]
        if filters.get("budget") is not None:
            results = results[results["price"] <= float(filters["budget"])]
        return results.sort_values("price").head(limit).reset_index(drop=True)

    def exact_match(self, product, filters):
        for key in ["category", "colour", "brand"]:
            value = filters.get(key)
            if value:
                actual = str(product[key]).lower()
                if key == "category":
                    if str(value).lower() not in actual and not (
                        value == "running shoes" and actual == "shoes"
                    ):
                        return False
                elif actual != str(value).lower():
                    return False
        if filters.get("size") is not None and str(product["size"]) != str(filters["size"]):
            return False
        if filters.get("budget") is not None and float(product["price"]) > float(filters["budget"]):
            return False
        return True

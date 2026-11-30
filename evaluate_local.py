"""Local smoke-test evaluator for the demo project; not the official competition evaluator."""
from engine.predictor import extract_filters
from engine.search import ProductSearch
from pathlib import Path

searcher = ProductSearch(catalogue_path=Path(__file__).parent / "data" / "catalogue.csv")
tests = [
    ("black running shoes size 9 under 2000", {"category":"running shoes","colour":"black","size":9,"budget":2000}),
    ("white Adidas shoes size 8", {"category":"shoes","colour":"white","brand":"adidas","size":8}),
    ("black shoes no wait white shoes", {"category":"shoes","colour":"white"}),
]
passed = 0
for text, expected in tests:
    got = extract_filters(text)
    ok = all(got.get(k) == v for k,v in expected.items())
    print(("PASS" if ok else "FAIL"), text, "=>", got)
    passed += ok
print(f"{passed}/{len(tests)} tests passed")

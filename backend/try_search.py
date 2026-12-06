from app.engine.index import PlaceIndex

idx = PlaceIndex.from_file()
for query in [
    "romantic evening walk with a quiet atmosphere",
    "thrilling rides for kids",
    "street food and old markets",
]:
    print(f"\n{query}")
    for place, score in idx.search(query, k=5):
        print(f"  {score:.3f}  {place['name']}")
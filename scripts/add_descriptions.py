import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / "data" / "places.json"

DESCRIPTIONS = {
    "india-gate": "War memorial arch on Rajpath with wide lawns, popular for evening walks, ice cream and lit-up views at night.",
    "qutub-minar": "12th-century UNESCO victory tower of red sandstone surrounded by ancient ruins, an iron pillar and carved arches.",
    "hauz-khas-village": "Trendy urban village with cafes, bars and boutiques overlooking a medieval reservoir and ruined tombs, lively at night.",
    "lotus-temple": "Bahai House of Worship shaped like a lotus flower, set in landscaped gardens, quiet and open to all faiths.",
    "adventure-island": "Amusement park in Rohini with rides, a water park and games, suited to families and thrill seekers.",
    "red-fort": "17th-century Mughal fort of red sandstone in Old Delhi with museums, palaces and a evening sound and light show.",
    "humayun-tomb": "UNESCO Mughal garden tomb that inspired the Taj Mahal, with symmetrical lawns and Persian-style architecture.",
    "jama-masjid": "One of India's largest mosques, built by Shah Jahan, with courtyards for thousands and a minaret climb over Old Delhi.",
    "lodhi-garden": "Landscaped park with 15th-century tombs, tree-lined paths and lawns, ideal for morning walks and quiet picnics.",
    "connaught-place": "Colonnaded circular market in central Delhi with restaurants, cafes, shops and nightlife.",
    "akshardham-temple": "Huge modern Hindu temple complex with carved stone, exhibitions, gardens and an evening water show.",
    "dilli-haat": "Open-air craft and food bazaar with regional handicrafts from across India and food stalls from every state.",
    "garden-of-five-senses": "Landscaped park with sculptures, themed gardens, walkways and cafes, popular for dates and festivals.",
    "national-rail-museum": "Museum of Indian railways with vintage locomotives, a toy train ride and simulators, good for families and kids.",
    "kingdom-of-dreams": "Live-entertainment venue in Gurugram with Bollywood-style theatre shows and themed food courts.",
    "chandni-chowk": "Crowded centuries-old Old Delhi market famous for street food, spice markets, sweets and narrow lanes.",
    "dlf-cyberhub": "Gurugram business hub with many restaurants, bars and live music venues, busy on evenings and weekends.",
    "rashtrapati-bhavan": "Presidential palace on Raisina Hill with grand Lutyens architecture and the Mughal Gardens when open.",
    "agrasen-ki-baoli": "Ancient stepwell near Connaught Place with rows of arched niches, a quiet heritage spot popular with photographers.",
    "national-museum": "Large museum of Indian art and archaeology covering Harappan artifacts, miniatures, sculpture and textiles.",
    "sarojini-nagar-market": "Busy budget market for clothes, accessories and bargains, best explored by bargaining.",
    "select-citywalk-mall": "Large upscale mall in Saket with international brands, restaurants, a cinema and open-air plazas.",
    "nehru-planetarium": "Planetarium with sky shows and astronomy exhibits, informative for students and curious visitors.",
    "raj-ghat": "Memorial garden where Mahatma Gandhi was cremated, a peaceful place with lawns and reflective atmosphere.",
    "jantar-mantar": "18th-century astronomical observatory with giant masonry instruments, compact and easy to see quickly.",
    "iskcon-temple": "Large Krishna temple with devotional music, prayers, a museum and a vegetarian restaurant.",
    "national-zoological-park": "Delhi Zoo with tigers, elephants, birds and open enclosures across wooded grounds, good for families.",
    "delhi-ridge": "Forested nature area with walking trails, birdlife and viewpoints, a calm escape from the city.",
    "bangla-sahib-gurudwara": "Sikh temple with a sacred pond, golden dome and a free community kitchen serving everyone.",
    "safdarjung-tomb": "Late Mughal garden tomb of marble and sandstone, less crowded than other monuments.",
    "majnu-ka-tila": "Tibetan refugee colony on the Yamuna with momo cafes, small shops and a youthful riverside feel, busy at night.",
    "jhandewalan": "Area known for a Hanuman temple, an electronics market and a local religious atmosphere.",
    "sunder-nursery": "Restored heritage park beside Humayun's Tomb with gardens, nurseries and Mughal-era monuments, calm in the mornings.",
    "khan-market": "Upscale shopping street with bookshops, boutiques, cafes and restaurants, lively in the evening.",
    "ski-india": "Indoor snow park offering skiing, snowboarding and snow play regardless of the weather.",
}

places = json.loads(PATH.read_text())
missing = [p["id"] for p in places if p["id"] not in DESCRIPTIONS]
assert not missing, f"No description for: {missing}"

for p in places:
    p["description"] = DESCRIPTIONS[p["id"]]

PATH.write_text(json.dumps(places, indent=2, ensure_ascii=False))
print(f"Updated {len(places)} descriptions")
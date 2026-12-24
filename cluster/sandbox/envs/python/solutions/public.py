import json

with open("data/services.json") as f:
    services = json.load(f)["services"]
names = sorted(s["name"] for s in services if s["public"])
with open("answers/public.json", "w") as f:
    json.dump(names, f)

import sys

import yaml

with open("data/app.yaml") as f:
    doc = yaml.safe_load(f)
box = doc["spec"]["template"]["spec"]["containers"][0]
box["image"] = box["image"].rsplit(":", 1)[0] + ":" + sys.argv[1]
with open("data/app.yaml", "w") as f:
    yaml.safe_dump(doc, f, sort_keys=False)

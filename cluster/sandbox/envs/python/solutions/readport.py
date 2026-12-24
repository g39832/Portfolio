import json
import sys

try:
    with open(sys.argv[1]) as f:
        print(json.load(f)["port"])
except FileNotFoundError:
    print("no such file:", sys.argv[1], file=sys.stderr)
    sys.exit(2)
except json.JSONDecodeError as e:
    print("bad JSON:", e, file=sys.stderr)
    sys.exit(3)

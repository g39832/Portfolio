import sys
import time
import urllib.request

for attempt in range(5):
    try:
        with urllib.request.urlopen(sys.argv[1], timeout=3) as r:
            print(r.read().decode())
        sys.exit(0)
    except OSError as e:
        print("try", attempt + 1, e, file=sys.stderr)
        time.sleep(0.2 * 2 ** attempt)
sys.exit(1)

import sys
import urllib.request

bad = 0
for url in sys.argv[1:]:
    try:
        urllib.request.urlopen(url, timeout=3).close()
        print(url, "up")
    except OSError:
        print(url, "DOWN")
        bad = 1
sys.exit(bad)

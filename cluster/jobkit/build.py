"""Writes cluster/k8s/67-jobkit.yaml with server.py, finder.py, letter.py and index.html inside a ConfigMap.

    python cluster/jobkit/build.py     # then commit + push main; Argo CD deploys it
"""
import hashlib, os
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "k8s", "67-jobkit.yaml")

def block(name):
    text = open(os.path.join(HERE, name), encoding="utf-8").read()
    return f"  {name}: |\n" + "".join(f"    {l}" if l.strip() else "\n" for l in text.splitlines(True)), text

srv, a = block("server.py"); fnd, c = block("finder.py"); let, d = block("letter.py"); page, b = block("index.html")
digest = hashlib.sha256((a + c + d + b).encode()).hexdigest()[:12]
TEMPLATE = open(os.path.join(HERE, "manifest.tmpl.yaml"), encoding="utf-8").read()
out = TEMPLATE.replace("__FILES__", srv + fnd + let + page).replace("__HASH__", digest)
open(OUT, "w", encoding="utf-8", newline="\n").write(out)
print("wrote", os.path.normpath(OUT), digest)

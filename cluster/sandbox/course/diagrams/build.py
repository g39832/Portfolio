"""Builds every lesson diagram into static/img/.   python diagrams/build.py

Each unit's diagrams are in diagrams/<unit>.py as functions named fig_<name>; every one is drawn and
saved as static/img/<name>.svg. Lessons show them with a line like:  ![Caption](img/<name>.svg)
"""
import glob, importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
made = []
for path in sorted(glob.glob(os.path.join(HERE, "*.py"))):
    if os.path.basename(path) in ("svg.py", "build.py"):
        continue
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in sorted(n for n in dir(mod) if n.startswith("fig_")):
        getattr(mod, name)().save(name[4:].replace("_", "-"))
        made.append(name[4:].replace("_", "-"))
print(len(made), "diagrams:", ", ".join(made))

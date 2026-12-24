"""Load a Python module that the participant edits, or its reference.

cocotb puts the exercise folder first on sys.path, so `import socmap` would always find
the participant's copy, also with SOLUTION=1. The Makefile lists such files in PY_FILES
and passes the chosen path of each in HIPV_OWN_PY ("socmap=/path/socmap.py ...").
load() imports that file under the module's own name, so a later
`from socmap import ...` gets it.
"""

import importlib.util
import os
import sys


def load(name):
    paths = dict(item.split("=", 1) for item in os.environ.get("HIPV_OWN_PY", "").split())
    if name not in paths:
        return importlib.import_module(name)
    spec = importlib.util.spec_from_file_location(name, paths[name])
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

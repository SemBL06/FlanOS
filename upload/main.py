import sys

# Keep host tools such as mpremote bound to MicroPython's filesystem module.
# On some builds the on-device /os folder can otherwise shadow the os alias.
try:
    import uos
    sys.modules["os"] = uos
except:
    pass

if "/os" not in sys.path:
    sys.path.insert(0, "/os")

import boot

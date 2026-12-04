# Switch the MOCK threat feed's fault mode (demonstration only) - Omar Tabsh, Sprint II
#   python -m scripts.omar.feed_mode slow|broken|error|html|normal
import sys

import requests

response = requests.post("http://127.0.0.1:18080/control/mode", json={"mode": sys.argv[1]}, timeout=5)
print(f"Mock threat feed mode -> {response.json()}")

"""Repeat the original integer calls with the new pinned command manifest."""
from pathlib import Path
import importlib.util

path = Path(__file__).resolve().parent.parent/'hia_v6_native_bridge/numeric.py'
spec = importlib.util.spec_from_file_location('bridge_numeric',path)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)
bridge.COMMANDS = '80776b15400b9964f507432318b73829f0f41bdd2e9fec01aee899892b9c9153'
if __name__=='__main__':
    bridge.main()

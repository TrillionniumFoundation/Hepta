"""Keep the timed Linux driver intact. Change only the pin for the held-out deployment paths."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import switch_driver
import switch
from horizon import need,digest

NEW='d52093b14fbc7843b7b135adfa924bf56a69032d7a031d0f101eca35b8019b96'
OLD='089353dc24ac32671ea92012d76490701a8953906b1acfaf1061c0d9a04f4cd1'


def script():
    text=switch_driver.script()
    need(sha256(text.encode()).hexdigest()==OLD and text.count(switch.FORECAST)==1,'original driver')
    return text.replace(switch.FORECAST,NEW)


def run(images):
    inputs=HERE/'priced.json'
    need(digest(images)==switch.INPUT and digest(inputs)==NEW,'inputs')
    packet=json.dumps([b64encode(p.read_bytes()).decode() for p in (images,inputs)]).encode()
    need(len(packet)<250000,'size')
    sys.stdout.buffer.write(subprocess.check_output([sys.executable,'-IB','-c',script()],input=packet,timeout=250))


if __name__=='__main__':
    run(Path(sys.argv[1]))

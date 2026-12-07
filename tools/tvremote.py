"""Send remote-control keys to the Samsung TV over its local websocket (the TV asks once to allow this device). python3 tools/tvremote.py KEY_EXIT [KEY_x ...]"""
import base64, json, os, socket, ssl, struct, sys, time
HOST = '192.168.0.100'; TOK = os.path.join(os.path.dirname(__file__), '..', 'design', '.tv_token'); token = open(TOK).read().strip() if os.path.exists(TOK) else ''
name = base64.b64encode(b'Christmas Express Dev').decode(); path = f'/api/v2/channels/samsung.remote.control?name={name}' + (f'&token={token}' if token else '')
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
s = ctx.wrap_socket(socket.create_connection((HOST, 8002), 10)); s.settimeout(35)
s.send((f'GET {path} HTTP/1.1\r\nHost: {HOST}:8002\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
b = b''
while b'\r\n\r\n' not in b: b += s.recv(4096)
b = b.split(b'\r\n\r\n', 1)[1]
def need(n):
    global b
    while len(b) < n: b += s.recv(65536)
    r, b = b[:n], b[n:]; return r
def rd():
    h = need(2); n = h[1] & 127
    if n == 126: n = struct.unpack('>H', need(2))[0]
    elif n == 127: n = struct.unpack('>Q', need(8))[0]
    return need(n)
def wr(t):
    d = t.encode(); m = os.urandom(4); n = len(d); h = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0xFE]) + struct.pack('>H', n)); s.send(h + m + bytes(c ^ m[i % 4] for i, c in enumerate(d)))
try:
    for _ in range(40):                                 # the TV may send a burst of touch events before it says connect
        j = json.loads(rd()); print('event', j.get('event'))
        if j.get('event') in ('ms.channel.connect', 'ms.channel.unauthorized', 'ms.channel.timeOut'): break
except socket.timeout: sys.exit('TIMEOUT: no one allowed the prompt on the TV')
if j.get('event') != 'ms.channel.connect': sys.exit(1)
t = j.get('data', {}).get('token')
if t: open(TOK, 'w').write(str(t))
for k in sys.argv[1:]:
    wr(json.dumps({'method': 'ms.remote.control', 'params': {'Cmd': 'Click', 'DataOfCmd': k, 'Option': 'false', 'TypeOfRemote': 'SendRemoteKey'}})); print('sent', k); time.sleep(1.2)

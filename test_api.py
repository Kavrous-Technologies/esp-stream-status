import json
import socket
import time
from pathlib import Path
from effects import api, state, triggers, led_color

# Exercise the firmware's HTTP functions with a local socket pair.
source = Path("code.py").read_text()
def animate():
    pass

exec(source[source.index("def respond"):source.index("ssid =")])


def request(path, data=None):
    body = json.dumps(data) if data is not None else ""
    method = "POST" if body else "GET"
    client, server = socket.socketpair()
    with client, server:
        client.sendall((f"{method} /{path} HTTP/1.1\r\nContent-Type: application/json\r\n"
                        f"Content-Length: {len(body)}\r\n\r\n" + body).encode())
        serve(server)
        reply = client.recv(8192)
        header, payload = reply.split(b"\r\n\r\n")
        assert header.startswith(b"HTTP/1.1 200")
        return json.loads(payload) if path else payload


def test_controls():
    assert triggers["live"]["color"] == "#ff0000"
    assert led_color("#ff0000") == (255, 0, 0)
    assert led_color("#00FF00") == (0, 255, 0)
    assert led_color("#0000ff") == (0, 0, 255)
    assert led_color("#ff2030") == (255, 4, 8)
    assert led_color("#808080") == (55, 55, 55)
    assert b"Pixel SLICE" in request("")
    assert request("api/state")["state"]["mode"] == "rainbow"
    assert request("api/state", {"speed": 0})["speed"] == 0
    request("api/triggers/live", {"mode": "chase"})
    assert request("api/fire/live", {})["mode"] == "chase"
    for bad in [{"mode":"off","speed":101},{"color":"#12345g"},{"brightness":True}]:
        try:
            request("api/state", bad)
        except ValueError:
            assert state["mode"] == "chase"
        else:
            raise AssertionError(bad)


if __name__ == "__main__":
    test_controls()

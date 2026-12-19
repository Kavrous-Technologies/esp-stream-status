import gc
import json
import os
import time
import board
import neopixel
import socketpool
import wifi
from rainbowio import colorwheel
from effects import api, state, led_color

pixels = neopixel.NeoPixel(board.IO10, 20, brightness=0.15, auto_write=False)
selected = state["color"]
linear_rgb = led_color(selected)
phase = 0
last = time.monotonic()


def animate():
    global phase, last, selected, linear_rgb
    now = time.monotonic()
    if now - last < 0.03:
        return
    phase = (phase + (now - last) * state["speed"] / 100) % 1
    last = now
    mode = state["mode"]
    if selected != state["color"]:
        selected = state["color"]
        linear_rgb = led_color(selected)
    color = linear_rgb
    level = state["brightness"] / 100
    if mode == "rainbow":
        color = colorwheel(int(phase * 256))
    elif mode == "pulse":
        level *= abs(2 * phase - 1)
    elif mode == "off":
        color = 0
    pixels.brightness = level
    if mode == "chase":
        pixels.fill(0)
        pixels[int(phase * len(pixels))] = color
    else:
        pixels.fill(color)
    pixels.show()


def respond(client, status, body, mime="application/json"):
    client.sendall(("HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %d\r\n"
                    "Cache-Control: no-store\r\nConnection: close\r\n\r\n"
                    % (status, mime, len(body))).encode())
    client.sendall(body)


buffer = bytearray(2048)


def serve(client):
    deadline = time.monotonic() + 2
    size = 0
    start = None
    while size < len(buffer) and time.monotonic() < deadline:
        animate()
        try:
            count = client.recv_into(memoryview(buffer)[size:])
        except OSError as error:
            if error.errno in (11, 116):
                continue
            raise
        if not count:
            return
        size += count
        raw = bytes(buffer[:size])
        if start is None:
            if b"\r\n\r\n" not in raw:
                continue
            header, rest = raw.split(b"\r\n\r\n", 1)
            start = len(header) + 4
            lines = header.decode().split("\r\n")
            method, path, version = lines[0].split()
            length = 0
            mime = ""
            for line in lines[1:]:
                key, value = line.lower().split(":", 1)
                if key == "content-length":
                    length = int(value)
                if key == "content-type":
                    mime = value.strip().split(";")[0]
            if length < 0:
                raise ValueError()
        if size >= start + length:
            if method == "GET" and path == "/":
                with open("index.html", "rb") as page:
                    return respond(client, "200 OK", page.read(), "text/html; charset=utf-8")
            if method == "POST" and mime != "application/json":
                raise ValueError()
            data = json.loads(raw[start:start+length].decode()) if length else {}
            result = api(method, path, data)
            return respond(client, "200 OK", json.dumps(result).encode())
    raise ValueError()


ssid = os.getenv("PIXEL_SSID")
password = os.getenv("PIXEL_PASSWORD")
if not ssid or not password:
    print("Set PIXEL_SSID and PIXEL_PASSWORD in settings.toml")
    while True:
        animate()
        time.sleep(0.01)

wifi.radio.hostname = "pixel-slice"
while not wifi.radio.ipv4_address:
    try:
        wifi.radio.connect(ssid, password, timeout=10)
    except (ConnectionError, OSError):
        print("Wi-Fi unavailable. Retrying in 15 seconds.")
        retry = time.monotonic() + 15
        while time.monotonic() < retry:
            animate()
            time.sleep(0.01)

address = wifi.radio.ipv4_address
try:
    import mdns
    discovery = mdns.Server(wifi.radio)
    discovery.hostname = "pixel-slice"
    discovery.advertise_service(service_type="_http", protocol="_tcp", port=80)
    print("Pixel SLICE http://pixel-slice.local/")
except (ImportError, OSError, RuntimeError):
    print("mDNS unavailable")

pool = socketpool.SocketPool(wifi.radio)
server = pool.socket(pool.AF_INET, pool.SOCK_STREAM)
server.bind(("0.0.0.0", 80))
server.listen(2)
server.setblocking(False)
print("Pixel SLICE http://%s/" % address)
while True:
    animate()
    try:
        client, peer = server.accept()
    except OSError:
        time.sleep(0.003)
        continue
    try:
        client.settimeout(0.05)
        try:
            serve(client)
        except KeyError:
            respond(client, "404 Not Found", b'{"error":"Unknown endpoint"}')
        except (ValueError, TypeError, RuntimeError):
            respond(client, "400 Bad Request", b'{"error":"Invalid request"}')
    except OSError:
        pass
    finally:
        client.close()
        gc.collect()

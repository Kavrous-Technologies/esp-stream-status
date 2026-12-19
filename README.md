# ESP stream status

BREAD ESP32-S2 hosts a local control page for a 20-LED Pixel SLICE on IO10.
The connected board uses CircuitPython 11.0.0 with `lib/neopixel.mpy` and `lib/adafruit_pixelbuf.mpy`.

## Connect

Connect to the same trusted LAN as the board and open http://pixel-slice.local/
or use the DHCP address printed on USB serial. The board joins Wi-Fi only
and never creates a hotspot. Select an animation, then press **Apply to display**.
Start at the default 15% brightness. Check the available LED power budget
before increasing it.

**Save trigger** stores the form values under Live, Break or Idle.
Tap a trigger to recall it. Changes live in RAM. Restarting restores rainbow,
15% brightness and the built-in triggers. The page reads state on load.
Refresh after an external API call.

## Install or update

Back up existing board files. Install the matching CircuitPython bundle's
`neopixel.mpy` and `adafruit_pixelbuf.mpy` under `CIRCUITPY/lib`.
Create `CIRCUITPY/settings.toml` with your 2.4 GHz Wi-Fi credentials.

```toml
PIXEL_SSID = "your-network"
PIXEL_PASSWORD = "your-password"
```

Copy effects.py, index.html and code.py to CIRCUITPY. The board retries
failed connections after 15 seconds. Missing settings leave the animation
running offline. Credentials are stored in plaintext on the USB drive.
Git ignores local settings.toml. Anyone who can reach the device can control
the display over plain HTTP. Keep it off the public internet.

To restore the previous animation, copy original_rainbow.py to CIRCUITPY/code.py.

## API

Send JSON with Content-Type application/json. State updates merge supplied
fields. Saving a trigger replaces its settings. Firing it applies those fields
and leaves others unchanged. Trigger names are live, break and idle.

```sh
base=http://pixel-slice.local/api
curl "$base/state"
curl -H 'Content-Type: application/json' -d '{"mode":"solid","color":"#8844ff"}' "$base/state"
curl -H 'Content-Type: application/json' -d '{"mode":"pulse","color":"#ff2020","speed":60}' "$base/triggers/live"
curl -H 'Content-Type: application/json' -d '{}' "$base/fire/live"
```

Modes are rainbow, solid, chase, pulse and off. Color uses sRGB #RRGGBB. Solid, pulse and chase convert to linear RGB before
scaling brightness. Very dark shades can round to black at low brightness.
Live uses pure red (#ff0000). Rainbow generates its own colors.
Brightness and speed accept integers from 0 through 100. Speed zero pauses
motion. Requests including headers must fit in 2048 bytes.

Run `python3 test_api.py` for local HTTP handler checks.

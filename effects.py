MODES = ("rainbow", "solid", "pulse", "chase", "off")
state = dict(mode="rainbow", color="#ff0000", brightness=15, speed=50)
triggers = {"live": dict(mode="solid", color="#ff0000"),
            "idle": dict(mode="rainbow"),
            "break": dict(mode="pulse", color="#ff9900")}


def led_color(hex_color):
    """Convert sRGB picker values to linear LED duty cycles before brightness."""
    channels = []
    for i in (1, 3, 5):
        c = int(hex_color[i:i+2], 16) / 255
        linear = c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        channels.append(int(linear * 255 + 0.5))
    return tuple(channels)


def validate(data):
    if type(data) != dict or not data:
        raise ValueError("Expected settings")
    for key, value in data.items():
        if key == "mode" and value in MODES:
            continue
        if key == "color" and isinstance(value, str) and len(value) == 7 and value.startswith("#"):
            if all(c in "0123456789abcdefABCDEF" for c in value[1:]):
                continue
        if key in ("brightness", "speed") and type(value) == int and 0 <= value <= 100:
            continue
        raise ValueError("Invalid setting")


def api(method, path, data):
    if method == "GET" and path == "/api/state":
        return dict(state=state, triggers=triggers)
    if method == "POST":
        if path == "/api/state":
            validate(data)
            state.update(data)
            return state
        name = path.split("/")[-1]
        if name in triggers:
            if path == "/api/triggers/" + name:
                validate(data)
                triggers[name] = data.copy()
                return triggers[name]
            if path == "/api/fire/" + name:
                state.update(triggers[name])
                return state
    raise KeyError(path)

"""WCAG 2.x contrast ratio for the Atlas palette."""


def luminance(hex_color: str) -> float:
    channels = [int(hex_color.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    r, g, b = linear
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: str, bg: str) -> float:
    lighter, darker = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


PAIRS = {
    "body text on white": ("#1f2937", "#ffffff"),
    "muted text on bubble": ("#4b5563", "#f9fafb"),
    "white on accent button": ("#ffffff", "#1d4ed8"),
    "placeholder #9ca3af": ("#9ca3af", "#ffffff"),
    "placeholder #6b7280": ("#6b7280", "#ffffff"),
}

for name, (fg, bg) in PAIRS.items():
    ratio = contrast(fg, bg)
    verdict = "AA ok" if ratio >= 4.5 else "fails AA"
    print(f"{name:28} {ratio:5.2f}:1  {verdict}")

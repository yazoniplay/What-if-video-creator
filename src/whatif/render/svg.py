"""Small helpers for building SVG strings, plus colour maths."""

from __future__ import annotations

import re
from xml.sax.saxutils import escape

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

BLACK = "#15131a"
LIME = "#bef248"


def is_hex(value: object) -> bool:
    return isinstance(value, str) and bool(_HEX.match(value))


def _rgb(color: str) -> tuple[int, int, int]:
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def mix(a: str, b: str, amount: float) -> str:
    """Blend colour a toward colour b by amount (0..1)."""
    return "#%02x%02x%02x" % tuple(
        round(x + (y - x) * amount) for x, y in zip(_rgb(a), _rgb(b))
    )


def lighten(color: str, amount: float) -> str:
    return mix(color, "#ffffff", amount)


def darken(color: str, amount: float) -> str:
    return mix(color, "#000000", amount)


def num(value: float) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def attr(**kwargs: object) -> str:
    parts = []
    for key, value in kwargs.items():
        if value is None:
            continue
        name = key.rstrip("_").replace("_", "-")
        if name == "xml-space":
            name = "xml:space"
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            text = num(value)
        else:
            text = str(value)
        parts.append(f'{name}="{escape(text, {chr(34): "&quot;"})}"')
    return " ".join(parts)


def el(name: str, body: str = "", **kwargs: object) -> str:
    attributes = attr(**kwargs)
    opening = f"<{name} {attributes}" if attributes else f"<{name}"
    return f"{opening}>{body}</{name}>" if body else f"{opening}/>"


def rect(x: float, y: float, w: float, h: float, fill: str = "none", **kw: object) -> str:
    return el("rect", x=x, y=y, width=w, height=h, fill=fill, **kw)


def circle(cx: float, cy: float, r: float, fill: str = "none", **kw: object) -> str:
    return el("circle", cx=cx, cy=cy, r=r, fill=fill, **kw)


def ellipse(cx: float, cy: float, rx: float, ry: float, fill: str = "none", **kw: object) -> str:
    return el("ellipse", cx=cx, cy=cy, rx=rx, ry=ry, fill=fill, **kw)


def line(x1: float, y1: float, x2: float, y2: float, stroke: str, width: float, **kw: object) -> str:
    return el(
        "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=stroke, stroke_width=width,
        stroke_linecap="round", **kw,
    )


def path(d: str, fill: str = "none", **kw: object) -> str:
    return el("path", d=d, fill=fill, **kw)


def group(body: str, **kw: object) -> str:
    return el("g", body, **kw)


class Canvas:
    """Collects <defs> (gradients, filters, clips) while shapes are drawn."""

    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self._defs: list[str] = []
        self._counter = 0

    def uid(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}{self._counter}"

    def add_def(self, xml: str) -> None:
        self._defs.append(xml)

    @staticmethod
    def _stops(stops: list[tuple]) -> str:
        out = []
        for stop in stops:
            offset, color = stop[0], stop[1]
            opacity = stop[2] if len(stop) > 2 else None
            out.append(el("stop", offset=offset, stop_color=color, stop_opacity=opacity))
        return "".join(out)

    def linear(self, stops: list[tuple], x1: float = 0, y1: float = 0,
               x2: float = 0, y2: float = 1) -> str:
        gid = self.uid("lg")
        self.add_def(el("linearGradient", self._stops(stops), id=gid, x1=x1, y1=y1, x2=x2, y2=y2))
        return f"url(#{gid})"

    def radial(self, stops: list[tuple], cx: float = 0.5, cy: float = 0.5, r: float = 0.5) -> str:
        gid = self.uid("rg")
        self.add_def(el("radialGradient", self._stops(stops), id=gid, cx=cx, cy=cy, r=r))
        return f"url(#{gid})"

    def blur(self, sigma: float) -> str:
        fid = self.uid("bl")
        self.add_def(
            el("filter", el("feGaussianBlur", stdDeviation=sigma), id=fid,
               x="-15%", y="-15%", width="130%", height="130%")
        )
        return f"url(#{fid})"

    def document(self, body: str) -> str:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" '
            f'height="{self.height}" viewBox="0 0 {self.width} {self.height}">'
            f"<defs>{''.join(self._defs)}</defs>{body}</svg>"
        )

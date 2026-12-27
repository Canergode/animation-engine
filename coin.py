"""The gold sovereign: a procedural coin with rim, relief, date and glint."""
from engine11 import *
def coin(c, x, y, r, sx=1.0, glint=0.0, shadow=True):
    """gold sovereign, front view: generic horseman relief and the date."""
    c.save(); c.translate(x, y)
    if shadow: ell(c, r * 0.05, r * 0.08, r * sx * 1.02, r * 1.02); fill(c, (0, 0, 0, 0.4))
    c.scale(max(0.04, sx), 1); R = r
    g = cairo.RadialGradient(-R * 0.3, -R * 0.36, R * 0.1, 0, 0, R); g.add_color_stop_rgba(0, *hexc('fff0a8')); g.add_color_stop_rgba(0.55, *hexc('e2b440')); g.add_color_stop_rgba(1, *hexc('a06f1c'))
    ell(c, 0, 0, R, R); c.set_source(g); c.fill_preserve(); c.set_source_rgba(*INK); c.set_line_width(max(2, R * 0.028)); c.stroke()
    for k in range(72):
        a = k * math.pi / 36; c.move_to((R * 0.98) * math.cos(a), (R * 0.98) * math.sin(a)); c.line_to(R * 0.93 * math.cos(a), R * 0.93 * math.sin(a))
    c.set_source_rgba(0.5, 0.34, 0.08, 0.8); c.set_line_width(R * 0.01); c.stroke()
    ell(c, 0, 0, R * 0.87, R * 0.87); c.set_source_rgba(0.6, 0.42, 0.1, 0.7); c.set_line_width(R * 0.014); c.stroke()
    c.scale(R / 300, R / 300); c.set_source_rgba(0.6, 0.42, 0.1, 0.92)
    ell(c, -20, -20, 88, 44); c.fill()
    for p in ([(40, -44), (84, -128), (128, -128), (118, -92), (92, -84), (74, -10)], [(-100, -10), (-150, 70), (-128, 78), (-70, 10)], [(36, 0), (92, 62), (70, 96), (54, 90), (68, 62), (10, 10)], [(-62, 0), (-84, 92), (-62, 92), (-34, 10)]): poly(c, p); c.fill()
    c.move_to(-104, -30); c.curve_to(-160, -50, -160, 10, -176, 26); c.set_line_width(12); c.stroke()
    poly(c, [(-52, -52), (-30, -138), (6, -138), (6, -50)]); c.fill(); ell(c, -10, -162, 22, 25); c.fill()
    c.move_to(0, -120); c.line_to(80, 40); c.set_line_width(9); c.stroke()
    c.move_to(-170, 132); c.curve_to(-90, 98, -20, 150, 60, 116); c.curve_to(110, 96, 150, 126, 178, 104); c.set_line_width(15); c.stroke()
    text(c, "1925", 0, 218, 60, (0.42, 0.28, 0.05, 1), face='Crimson Text', bold=True)
    c.restore()
    if glint: c.save(); c.move_to(x - r * sx * 0.7, y - r * 0.35); c.curve_to(x - r * sx * 0.55, y - r * 0.65, x - r * sx * 0.3, y - r * 0.78, x, y - r * 0.8); c.set_source_rgba(1, 1, 0.92, 0.45 * glint); c.set_line_width(r * 0.06); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke(); c.restore()

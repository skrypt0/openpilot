import raylib_nb as rl

_Color = type(rl.WHITE)  # rl.Color is a function, so isinstance needs the real type
_STEPS = 64              # the dim is quantized, so the color cache is rebuilt rarely


class Dimmer:
  """Darkens the whole screen by scaling colors as they're drawn.

  Scaling every color by (1 - dim) gives the same picture as a translucent black overlay, because scaling commutes
  with alpha blending. The overlay costs a full-screen blend on the CPU every frame, this costs nothing per pixel."""

  def __init__(self):
    self.dim = 0.0
    self._cache: dict[tuple[int, int, int, int], object] = {}
    self._installed = False

  def set(self, dim: float):
    dim = round(min(max(dim, 0.0), 1.0) * _STEPS) / _STEPS
    if dim != self.dim:
      self.dim = dim
      self._cache.clear()

  def color(self, c):
    if self.dim <= 0.0:
      return c
    key = (c.r, c.g, c.b, c.a)
    out = self._cache.get(key)
    if out is None:
      k = 1.0 - self.dim
      out = self._cache[key] = rl.Color(round(c.r * k), round(c.g * k), round(c.b * k), c.a)
    return out

  def lut(self, curve):
    """rl.cpu.nv12's lookup table, darkened"""
    return curve if self.dim <= 0.0 else (curve * (1.0 - self.dim) + 0.5).astype(curve.dtype)

  def _wrap(self, orig):
    color = self.color

    def wrapper(*args, **kwargs):
      if self.dim <= 0.0:
        return orig(*args, **kwargs)
      return orig(*[color(a) if type(a) is _Color else a for a in args],
                  **{k: color(v) if type(v) is _Color else v for k, v in kwargs.items()})
    return wrapper

  def install(self):
    """darken the colors of every raylib draw call. Call after the other patches of rl's draw functions"""
    if self._installed:
      return
    self._installed = True
    for name in [n for n in dir(rl) if n.startswith("draw_")]:
      vars(rl)[name] = self._wrap(getattr(rl, name))
    for name in ("blit", "rect"):
      setattr(rl.cpu, name, self._wrap(getattr(rl.cpu, name)))


dimmer = Dimmer()

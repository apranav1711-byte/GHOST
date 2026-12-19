# Replay rendering changes

The mentor review was checked against processor/replay.html. The GPU target was
fixed to twice the depth dimensions. It now follows the displayed image footprint
with a 2x logical-resolution cap; mesh resolution remains unchanged. Camera textures
have full mip chains, trilinear minification and up to 8x anisotropy when available.
Depth textures retain nearest sampling. Sharpening is off by default and, when
selected, uses screen-space texture derivatives with reduced strength.

Derivative fold/slope checks compensate for render scale. Gap probes use scaled
pixel distances; picking converts logical coordinates to the actual framebuffer.
Pan and inspect overlays remain in logical coordinates. Both framebuffer color
targets and depth storage resize together.

Validation: desktop high-DPI, mobile resize, frame change, orbit, picking and
optional sharpening passed in headless Chrome without page errors. On the square
fixture the GPU target increased from 960x960 to 1488x1488. Hands fixture rendered
at 1104x620 and picking returned a valid surface identifier. This addresses render
sampling, not reconstruction accuracy. Existing exported HTML must be regenerated
to receive the updated renderer; bundled examples are not silently rewritten.

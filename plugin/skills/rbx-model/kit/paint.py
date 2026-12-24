"""Paints the example. Put your own recipe here."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from texels import Sheet, step

s = Sheet()
x, y, z = s.P.T
big, middle, fine = s.noise(60, 2), s.noise(9, 3), s.noise(1.8, 2)
paint, wheel, steel, brass = (s.zone(n) for n in ('paint', 'wheel', 'steel', 'brass'))
coat = paint | wheel

# No paint is quite even, and a casting shows its grain through it.
s.color *= (1 + coat * (.14 * (big - .5) + .06 * (fine - .5)))[:, None]
s.rough += coat * .12 * (middle - .5) + (steel | brass) * .12 * (middle - .5)
s.height += s.on('Body/casting*', 'Body/pad*') * .12 * (fine - .5)

# The lettering is cut into the plate and filled with black.
ink = s.picture('build/plate.png', 42, s.on('Body/plate_front'), 21 - x, 10 - z)[:, 0]
s.lay(ink * .9, (.05, .05, .055), .6, 0)
s.height -= .15 * ink

# Hands and spanners wear the edges through to the metal, and never evenly.
bare = s.worn * step(.5, .64, middle) * coat
s.lay(step(0, .5, bare), (.33, .10, .06), .75, 0)  # a rusty line round the bare metal
s.lay(step(.5, .9, bare), (.62, .61, .60), .42, .9)

# Rust runs down from the bolts, dust lies on what faces up, and corners are darker.
rust = steel * (1 - s.shade) * step(.35, .7, middle)
s.lay(rust * .8, (.36, .17, .08), .85, .1)
s.lay(step(.4, 1, s.N[:, 2]) * (.3 + .7 * middle) * .22, (.55, .50, .44), .8, 0)
s.color *= (1 - .55 * (1 - s.shade))[:, None]
s.save()

"""The example: a pipe with a gate valve, whose wheel turns. Put your own parts here."""
import math
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapes import FRONT, MIRROR, RIGHT, UP, Part, finish, rounded, spin

ZONES = dict(paint=((.13, .30, .45), .42, 0), wheel=((.70, .09, .07), .36, 0), steel=((.70, .70, .71), .36, 1), brass=((.84, .67, .40), .34, 1),
             plate=((.80, .81, .82), .32, 1), dark=((.05, .05, .05), .9, 0))

body = Part('Body')
body.turned([('disc', 'paint', [(0, -40), (20, -38), (33, -28)]), ('side', 'paint', [(33, -28), (38, -11), (38, 11), (33, 28), (24, 38), (24, 52)]), ('disc', 'paint', [(24, 52), (36, 52)]),
             ('side', 'paint', [(36, 52), (36, 60)]), ('disc', 'paint', [(36, 60), (18, 60)]), ('side', 'paint', [(18, 60), (16.5, 84)]), ('disc', 'paint', [(16.5, 84), (10, 84)])], 24, (0, 0, 0), UP, FRONT, 'casting')
body.nut((0, 0, 83), UP, RIGHT, 26, 12, 'brass', 'gland')
body.rod([(0, 0, 94), (0, 0, 112)], 5, 8, 'steel', 'stem', ends=(False, False))
with body.repeat(*(spin(90 * k, about=(0, 0, 0)) for k in (1, 2, 3))):
    body.nut((20.5, 20.5, 60), UP, RIGHT, 9, 5.5, 'steel', 'bonnet_bolt')
with body.repeat(MIRROR):  # the pipe has two ends
    body.rod([(26, 0, 0), (139, 0, 0)], 24, 18, 'paint', 'pipe', ends=(False, False))
    body.turned([('disc', 'paint', [(22, 0), (46, 0)]), ('side', 'paint', [(46, 0), (46, 12)]), ('disc', 'steel', [(46, 12), (18, 12)]), ('side', 'dark', [(18, 12), (18, -40)]), ('disc', 'dark', [(18, -40), (0, -40)])],
                24, (138, 0, 0), RIGHT, UP, 'flange')
    with body.repeat(*(spin(90 * k, RIGHT) for k in (1, 2, 3))):
        body.nut((138, 24.7, 24.7), (-1, 0, 0), UP, 13, 8, 'steel', 'flange_bolt')
body.slab(rounded(48, 26, 5), 'y', 20, 39, 'paint', 'pad')
body.slab(rounded(42, 20, 2.5), 'y', 39, 40, 'plate', 'plate')
with body.repeat(spin(180, FRONT)):
    body.turned([('disc', 'steel', [(1.6, 0), (1.2, .7), (0, 1)])], 6, (18.4, 40, 0), FRONT, UP, 'rivet')

wheel = Part('Wheel', (0, 0, 112))
rim = [(54 + 6 * math.cos(math.radians(a)), 8 + 6 * math.sin(math.radians(a))) for a in range(-90, 271, 45)]
wheel.turned([('side', 'wheel', rim)], 32, (0, 0, 112), UP, FRONT, 'rim')
wheel.turned([('disc', 'wheel', [(5, -5), (12, -5)]), ('side', 'wheel', [(12, -5), (12, 9)]), ('disc', 'wheel', [(12, 9), (0, 9)])], 14, (0, 0, 112), UP, FRONT, 'hub')
with wheel.repeat(*(spin(72 * k) for k in range(1, 5))):
    wheel.rod([(9, 0, 113), (28, 0, 115), (51, 0, 120)], (5, 4, 4), 8, 'wheel', 'spoke', ends=(False, False))
wheel.nut((0, 0, 121), UP, RIGHT, 13, 7, 'steel', 'cap')

finish('GateValve', [body, wheel], ZONES, sheet=1024, shares={'Body/plate_front': 2.5, '.*bolt.*|.*_back|Body/flange[34]': .6})

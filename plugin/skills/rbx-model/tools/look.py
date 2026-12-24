"""Pictures of a GLB or .blend with the back of every face left clear, as the game draws it, so a missing face shows as a hole.

blender -b --factory-startup --python-exit-code 1 -P look.py -- model folder [--at x,y,z x,y,z] [--size .3] [--from 30,10 210,10] [--skip Hood,Door] [--pink] [--tall 150]

Without options: two sheets of four views, the last of them the whole model as small as the game often shows it.
--at     the middle of one close-up or of several, in metres on Blender's axes. --size is how much of the model each takes in.
--from   where to look from: az,el in degrees. az 0 is the front (+y), 90 its right, 180 the back, 270 its left.
--skip   parts to leave out, to see what is behind them.
--pink   paints the backs of faces instead, which tells a hole from an opening that belongs there.
--tall   how many pixels high the small view shows the model.

Every picture gets a new number in its name. The first line says when the model was written, so you can tell an old one."""
import argparse
import os
import sys
import time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import stage

pair = lambda t: [float(q) for q in t.split(',')]
arg = argparse.ArgumentParser(prog='look.py')
arg.add_argument('model')
arg.add_argument('folder')
arg.add_argument('--at', type=pair, nargs='+')
arg.add_argument('--size', type=float, default=.3)
arg.add_argument('--from', type=pair, nargs='+', dest='way')
arg.add_argument('--skip', default='')
arg.add_argument('--pink', action='store_true')
arg.add_argument('--tall', type=int, default=150)
arg = arg.parse_args(sys.argv[sys.argv.index('--') + 1:])
print(f'\n{arg.model}, written at', time.strftime('%H:%M:%S on %d %B', time.localtime(os.path.getmtime(arg.model))))
points = stage.load(arg.model, arg.skip, arg.pink)
low, high = points.min(0), points.max(0)
stem = os.path.splitext(os.path.basename(arg.model))[0]
ways = arg.way or [(35, 15), (90, 5), (215, 15), (270, 5)]
stage.light(low[2] if all(el >= 0 for _, el in ways) else None)
stage.cycles()


def sheet(ways, points, name, small=False, shape=1.33):
    """Four to a sheet, read left to right and then down. shape is how wide a cell is for its height."""
    for k in range(0, len(ways), 4):
        four = ways[k:k + 4]
        across = 1 if shape > 2 or len(four) + small == 1 else 2 if shape > .7 else 4
        w = 1600 // across
        h = round(w / shape)
        cells = []
        for az, el in four:
            stage.camera(points, az, el, w, h)
            cells.append(stage.shoot())
        if small:
            wide = min(w, arg.tall * 4)
            stage.camera(points, 35, 15, wide, arg.tall)
            cell, y, x = np.full((h, w, 4), (.3, .32, .35, 1), 'f4'), (h - arg.tall) // 2, (w - wide) // 2
            cell[y:y + arg.tall, x:x + wide] = stage.shoot()
            cells.append(cell)
        cells += [np.zeros_like(cells[0])] * (-len(cells) % across)
        stage.save(np.vstack([np.hstack(cells[i:i + across]) for i in range(0, len(cells), across)]), arg.folder, name)


if arg.at:
    r = arg.size / 2
    corner = np.array(np.meshgrid(*[(-r, r)] * 3)).reshape(3, -1).T * .6
    for at in arg.at:
        sheet(ways, corner + at, stem + '_close')
else:
    size = high - low
    sheet(ways, points, stem, shape=float(np.clip(max(size[:2]) / size[2], .5, 4) if not arg.way else 1.33))
    if not arg.way:
        sheet([(0, 8), (180, 8), (20, 80)], points, stem, small=True)

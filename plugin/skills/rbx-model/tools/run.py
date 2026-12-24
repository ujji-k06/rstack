"""Runs several jobs in one start of Blender. On a busy machine the start is what takes the time.

blender -b --factory-startup --python-exit-code 1 -P run.py -- check model.glb + look model.glb pictures --at 0,0,1 + look model.glb pictures

A job is a tool in this folder without its .py, or the path of any other script, and what that takes. A + stands between two jobs.
An error stops the rest. A check that finds problems doesn't, and then this exits 1 at the end."""
import os
import runpy
import sys
sys.dont_write_bytecode = True

here = os.path.dirname(os.path.abspath(__file__))
head = sys.argv[:sys.argv.index('--') + 1]
jobs, failed = [[]], 0
for word in sys.argv[len(head):]:
    if word == '+':
        jobs.append([])
    else:
        jobs[-1].append(word)
for name, *rest in jobs:
    path = name if name.endswith('.py') else f'{here}/{name}.py'
    print(f'\n== {name} ' + ' '.join(rest), flush=True)
    sys.argv = [*head, *rest]
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    try:
        runpy.run_path(path, run_name='__main__')
    except SystemExit as e:
        if e.code not in (None, 0, 1):
            raise  # a mistyped option, or a message
        failed = failed or e.code
    sys.path.pop(0)
sys.exit(1 if failed else 0)

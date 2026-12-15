#!/usr/bin/env python3
"""Run the whole replication package for "Britain Without Banking" (REStat short paper).

    python run_all.py

Runs one script per exhibit of the paper and of its online appendix, then the
numbers quoted in the text, each in a fresh interpreter, and stops at the first
failure. Tables go to output/tables, figures to output/figures, the series behind
them to output/series, the numbers in the text to output/text_numbers.csv and one
log per script to output/logs. About a minute in all.

Each exhibit script runs on its own from the data (python code/table1.py, ...),
in any order; only the last step reads what the exhibit scripts write.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(ROOT, 'code')
LOGS = os.path.join(ROOT, 'output', 'logs')

STEPS = [
    # (exhibit, script)
    ('Table 1', 'table1.py'),
    ('Table 2', 'table2.py'),
    ('Figure 1', 'figure1.py'),
    ('Figure 2', 'figure2.py'),
    ('Figure 3', 'figure3.py'),
    ('Table B.1 (online appendix)', 'tableB1.py'),
    ('Table B.2 (online appendix)', 'tableB2.py'),
    ('Table B.3 (online appendix)', 'tableB3.py'),
    ('Table B.4 (online appendix)', 'tableB4.py'),
    ('Table B.5 (online appendix)', 'tableB5.py'),
    ('Figure B.1 (online appendix)', 'figureB1.py'),
    ('Figure B.2 (online appendix)', 'figureB2.py'),
    ('Figure B.3 (online appendix)', 'figureB3.py'),
    ('numbers quoted in the text', 'text_numbers.py'),
]


def main():
    os.makedirs(LOGS, exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', MPLBACKEND='Agg')
    t_all = time.time()
    for what, script in STEPS:
        t0 = time.time()
        p = subprocess.run([sys.executable, os.path.join(CODE, script)], cwd=ROOT, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        with open(os.path.join(LOGS, script[:-3] + '.log'), 'w', encoding='utf-8') as fh:
            fh.write(p.stdout.replace(ROOT + os.sep, ''))
        print(f'{"ok " if p.returncode == 0 else "FAILED"}  {script:<26} {time.time() - t0:5.1f}s   {what}', flush=True)
        if p.returncode != 0:
            print(p.stdout[-3000:])
            sys.exit(f'{script} failed; see output/logs/{script[:-3]}.log')
    print(f'\nall {len(STEPS)} steps ran in {time.time() - t_all:.0f} seconds; results in output/')


if __name__ == '__main__':
    main()

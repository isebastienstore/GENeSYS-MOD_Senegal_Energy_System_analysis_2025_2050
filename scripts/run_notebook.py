"""Execute a project notebook sequentially and retain tables and figures.

Author: Ahmany Dan-Baibe Sébastien
Usage: python scripts/run_notebook.py scripts/calibration/industry/calibrate_industry_2025.ipynb
Run each notebook in a fresh process with its required Python environment.
"""
from pathlib import Path
import argparse
import os
import platform
import nbformat

PROJECT_ROOT = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('notebook', help='Notebook path relative to the project root')
args = parser.parse_args()
relative_path = Path(args.notebook)
if relative_path.is_absolute():
    parser.error('Use a path relative to the project root.')
path = (PROJECT_ROOT / relative_path).resolve()
if not path.is_relative_to(PROJECT_ROOT):
    parser.error('The notebook must be inside the project.')
cache = PROJECT_ROOT / 'scripts' / '.runtime'
cache.mkdir(exist_ok=True)
os.environ.setdefault('MPLCONFIGDIR', str(cache / 'matplotlib'))
os.environ.setdefault('IPYTHONDIR', str(cache / 'ipython'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from IPython.core.interactiveshell import InteractiveShell
from IPython.core.pylabtools import print_figure
from IPython.utils.capture import capture_output

os.chdir(path.parent)
notebook = nbformat.read(path, as_version=4)
shell = InteractiveShell.instance()
figures = []

def show(*args, **kwargs):
    for number in plt.get_fignums():
        figure = plt.figure(number)
        png = print_figure(figure, fmt='png', base64=True)
        figures.append(nbformat.v4.new_output('display_data',
            data={'image/png': png, 'text/plain': '<Matplotlib figure>'}))
    plt.close('all')

plt.show = show
count = 0
for i, cell in enumerate(notebook.cells):
    if cell.cell_type != 'code':
        continue
    count += 1
    figures.clear()
    print(f'Cell {i} ({count})', flush=True)
    with capture_output() as captured:
        result = shell.run_cell(cell.source, store_history=False)
        if plt.get_fignums():
            show()
    error = result.error_before_exec or result.error_in_exec
    if error:
        print(captured.stdout, captured.stderr)
        raise RuntimeError(f'Cell {i} failed in {relative_path}') from error
    cell.execution_count = count
    cell.outputs = []
    for name, value in [('stdout', captured.stdout), ('stderr', captured.stderr)]:
        if value:
            cell.outputs.append(nbformat.v4.new_output('stream', name=name, text=value))
    for item in captured.outputs:
        cell.outputs.append(nbformat.v4.new_output('display_data', data=item.data, metadata=item.metadata))
    cell.outputs.extend(figures)
notebook.metadata['execution_validation'] = {
    'method': 'Sequential IPython execution in a fresh process',
    'python_version': platform.python_version(),
    'code_cells': count,
    'status': 'All cells executed successfully',
}
nbformat.validate(notebook)
nbformat.write(notebook, path)
print(f'{count} code cells executed; notebook saved: {relative_path}')

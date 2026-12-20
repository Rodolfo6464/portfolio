import os
import nbformat
from nbclient import NotebookClient

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_notebook_roda_do_zero():
    nb = nbformat.read(os.path.join(AQUI, "quemvaiatrasar.ipynb"), as_version=4)
    NotebookClient(nb, timeout=1200, kernel_name="python3", resources={"metadata": {"path": AQUI}}).execute()
    erros = [o for c in nb.cells if c.cell_type == "code" for o in c.get("outputs", []) if o.output_type == "error"]
    assert not erros

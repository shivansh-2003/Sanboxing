"""
Sandbox layer — wraps E2B's code interpreter.

Responsibilities:
  1. Upload the user's DataFrame into the sandbox as a CSV.
  2. Prepend a "preamble" that reads the CSV back into `df` so the
     LLM-generated code can reference it without knowing the data source.
  3. Execute the LLM code.
  4. Retrieve the output file (/tmp/chart.png or /tmp/chart.json).
  5. Return it as base64 (images) or raw JSON string (plotly).

Why upload as CSV instead of injecting JSON into the code?
  - Avoids giant string literals in the code cell.
  - Lets pandas infer dtypes naturally on read.
  - Keeps the generated code clean and reusable.
"""
import base64
import os
from dotenv import load_dotenv
load_dotenv()
from e2b_code_interpreter import Sandbox
# ── Preambles injected BEFORE the LLM-generated code ─────────────────────────

MATPLOTLIB_PREAMBLE = """\
import pandas as pd
import matplotlib
matplotlib.use("Agg")          # headless — no display needed
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns

df = pd.read_csv("/tmp/data.csv")
"""

PLOTLY_PREAMBLE = """\
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

df = pd.read_csv("/tmp/data.csv")
"""


def run_in_sandbox(
    *,
    csv_bytes: bytes,
    generated_code: str,
    library: str,
) -> dict:
    """
    Executes generated_code inside an E2B sandbox.

    Args:
        csv_bytes:      The user's DataFrame serialised as UTF-8 CSV bytes.
        generated_code: Python code produced by the LLM.
        library:        'matplotlib' or 'plotly'

    Returns a dict with keys:
        success        bool
        stdout         str  (combined stdout lines)
        image_base64   str | None   (matplotlib PNG, base64-encoded)
        plotly_json    str | None   (plotly figure JSON)
        error          str | None
    """
    preamble = MATPLOTLIB_PREAMBLE if library == "matplotlib" else PLOTLY_PREAMBLE
    full_code = preamble + "\n" + generated_code

    with Sandbox.create(api_key=os.getenv("E2B_API_KEY")) as sandbox:

        # ── 1. Upload the CSV data ─────────────────────────────────────────
        sandbox.files.write("/tmp/data.csv", csv_bytes)

        # ── 2. Execute the combined code ───────────────────────────────────
        execution = sandbox.run_code(full_code)

        stdout = "\n".join(execution.logs.stdout) if execution.logs.stdout else ""
        stderr = "\n".join(execution.logs.stderr) if execution.logs.stderr else ""

        # ── 3. Check for execution errors ─────────────────────────────────
        if execution.error:
            return {
                "success": False,
                "stdout": stdout,
                "image_base64": None,
                "plotly_json": None,
                "error": f"{execution.error.name}: {execution.error.value}\n{stderr}",
            }

        # ── 4. Retrieve output file ────────────────────────────────────────
        if library == "matplotlib":
            try:
                png_data = sandbox.files.read("/tmp/chart.png", format="bytes")
                if isinstance(png_data, str):
                    png_data = png_data.encode("latin-1")
                image_b64 = base64.b64encode(png_data).decode("utf-8")
                return {
                    "success": True,
                    "stdout": stdout,
                    "image_base64": image_b64,
                    "plotly_json": None,
                    "error": None,
                }
            except Exception as exc:
                return {
                    "success": False,
                    "stdout": stdout,
                    "image_base64": None,
                    "plotly_json": None,
                    "error": f"Chart file not found — the code may not have called plt.savefig(). Detail: {exc}",
                }

        else:  # plotly
            try:
                json_data = sandbox.files.read("/tmp/chart.json")
                if isinstance(json_data, bytes):
                    json_data = json_data.decode("utf-8")
                return {
                    "success": True,
                    "stdout": stdout,
                    "image_base64": None,
                    "plotly_json": json_data,
                    "error": None,
                }
            except Exception as exc:
                return {
                    "success": False,
                    "stdout": stdout,
                    "image_base64": None,
                    "plotly_json": None,
                    "error": f"Plotly JSON file not found — the code may not have called fig.write_json(). Detail: {exc}",
                }
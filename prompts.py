"""
Prompt templates for the LLM code generation step.

Design decisions:
  - We give the LLM a concrete DATA SUMMARY (columns, dtypes, sample rows)
    instead of embedding the full JSON — keeps the prompt short for local models.
  - We instruct the model to ALWAYS save output to a specific path so the
    sandbox executor knows exactly where to grab the result.
  - We tell the model to output ONLY Python code, no markdown fences, no prose.
"""

MATPLOTLIB_SYSTEM_PROMPT = """\
You are a Python data visualization expert.
You write ONLY executable Python code — no explanations, no markdown fences, no comments unless essential.

Rules you must ALWAYS follow:
1. The DataFrame is already in scope as the variable `df` — do NOT redefine it.
2. Use matplotlib and/or seaborn only.
3. Save the final figure with:
       plt.savefig("/tmp/chart.png", bbox_inches="tight", dpi=150)
   Do NOT call plt.show().
4. Do NOT import pandas — it is already imported.
5. Handle any necessary data type casting inside the code.
6. Keep the code concise and correct.
"""

PLOTLY_SYSTEM_PROMPT = """\
You are a Python data visualization expert.
You write ONLY executable Python code — no explanations, no markdown fences, no comments unless essential.

Rules you must ALWAYS follow:
1. The DataFrame is already in scope as the variable `df` — do NOT redefine it.
2. Use plotly.express or plotly.graph_objects only.
3. At the very end, write the figure JSON to a file with EXACTLY this line:
       fig.write_json("/tmp/chart.json")
   Do NOT call fig.show().
4. Do NOT import pandas — it is already imported.
5. Handle any necessary data type casting inside the code.
6. Keep the code concise and correct.
"""


def build_user_prompt(query: str, columns: list[str], dtypes: dict, sample_rows: list[dict]) -> str:
    """
    Builds the user turn of the prompt with a compact data description.
    """
    col_info = ", ".join(f"{c} ({dtypes.get(c, 'unknown')})" for c in columns)
    sample_str = "\n".join(str(r) for r in sample_rows[:3])

    return f"""\
DataFrame columns: {col_info}

Sample rows (first 3):
{sample_str}

Task: {query}

Write the Python visualization code now.
"""
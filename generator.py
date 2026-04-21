"""
LLM layer — talks to Ollama and returns raw generated code.

Ollama's chat() mirrors the OpenAI messages format, so swapping to
any other OpenAI-compatible backend (vLLM, LM Studio, etc.) is trivial.
"""
import re
import ollama
from prompts import (
    MATPLOTLIB_SYSTEM_PROMPT,
    PLOTLY_SYSTEM_PROMPT,
    build_user_prompt,
)


def _strip_code_fences(text: str) -> str:
    """
    Local models often wrap their output in ```python ... ``` despite being
    told not to. This strips them defensively.
    """
    # Remove leading/trailing fences
    text = re.sub(r"^```(?:python)?\n?", "", text.strip())
    text = re.sub(r"\n?```$", "", text.strip())
    return text.strip()


def generate_viz_code(
    *,
    query: str,
    columns: list[str],
    dtypes: dict,
    sample_rows: list[dict],
    library: str,
    model: str = "gpt-oss:20b",
) -> str:
    """
    Calls Ollama and returns clean, executable Python code.

    Args:
        query:       User's natural language chart request.
        columns:     DataFrame column names.
        dtypes:      Column-name → dtype-string mapping.
        sample_rows: First few rows as list of dicts.
        library:     'matplotlib' or 'plotly'
        model:       Ollama model tag (e.g. 'llama3.2', 'codellama', 'mistral')

    Returns:
        Python source code as a string.
    """
    system_prompt = (
        MATPLOTLIB_SYSTEM_PROMPT if library == "matplotlib" else PLOTLY_SYSTEM_PROMPT
    )

    user_message = build_user_prompt(
        query=query,
        columns=columns,
        dtypes=dtypes,
        sample_rows=sample_rows,
    )

    response = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": user_message},
        ],
        options={
            "temperature": 0.1,   # Low temp → more deterministic code
            "num_predict": 1024,
        },
    )

    raw_code = response["message"]["content"]
    return _strip_code_fences(raw_code)
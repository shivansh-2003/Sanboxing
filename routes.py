"""
API route — the single endpoint that orchestrates the full pipeline:

  User data (JSON) → DataFrame → CSV bytes
        ↓
  Ollama LLM (prompt + data summary → generated Python code)
        ↓
  E2B Sandbox (preamble + generated code → chart output file)
        ↓
  Response (base64 PNG or Plotly JSON)
"""
import io
import pandas as pd
from fastapi import APIRouter, HTTPException
from models import VisualizeRequest, VisualizeResponse
from generator import generate_viz_code
from executor import run_in_sandbox

router = APIRouter()


@router.post("/visualize", response_model=VisualizeResponse)
async def visualize(req: VisualizeRequest):
    # ── Step 1: Parse user data into a DataFrame ───────────────────────────
    try:
        df = pd.DataFrame(req.data_json)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Invalid data_json: {exc}")

    if df.empty:
        raise HTTPException(status_code=422, detail="data_json must not be empty.")

    # ── Step 2: Build a compact data summary for the LLM prompt ───────────
    columns = df.columns.tolist()
    dtypes  = {col: str(df[col].dtype) for col in columns}
    sample_rows = df.head(5).to_dict(orient="records")

    # ── Step 3: Generate visualization code via Ollama ────────────────────
    try:
        generated_code = generate_viz_code(
            query=req.query,
            columns=columns,
            dtypes=dtypes,
            sample_rows=sample_rows,
            library=req.library,
            model=req.ollama_model,
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Ollama error: {exc}")

    # ── Step 4: Serialize DataFrame to CSV bytes for sandbox upload ────────
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_bytes = csv_buffer.getvalue().encode("utf-8")

    # ── Step 5: Run generated code inside E2B sandbox ─────────────────────
    try:
        result = run_in_sandbox(
            csv_bytes=csv_bytes,
            generated_code=generated_code,
            library=req.library,
        )
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Sandbox error: {exc}")

    # ── Step 6: Return structured response ────────────────────────────────
    return VisualizeResponse(
        success=result["success"],
        library=req.library,
        generated_code=generated_code,
        image_base64=result.get("image_base64"),
        plotly_json=result.get("plotly_json"),
        stdout=result.get("stdout"),
        error=result.get("error"),
    )


@router.post("/visualize/retry", response_model=VisualizeResponse)
async def visualize_with_retry(req: VisualizeRequest):
    """
    Same as /visualize but retries once with the error fed back to the LLM.
    Useful when the model produces code with minor bugs.
    """
    df = pd.DataFrame(req.data_json)
    columns    = df.columns.tolist()
    dtypes     = {col: str(df[col].dtype) for col in columns}
    sample_rows = df.head(5).to_dict(orient="records")

    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_bytes  = csv_buffer.getvalue().encode("utf-8")

    generated_code = generate_viz_code(
        query=req.query,
        columns=columns,
        dtypes=dtypes,
        sample_rows=sample_rows,
        library=req.library,
        model=req.ollama_model,
    )

    result = run_in_sandbox(
        csv_bytes=csv_bytes,
        generated_code=generated_code,
        library=req.library,
    )

    # ── Retry once if sandbox execution failed ─────────────────────────────
    if not result["success"] and result.get("error"):
        retry_query = (
            f"{req.query}\n\n"
            f"The previous attempt failed with this error:\n{result['error']}\n"
            f"Fix the code."
        )
        generated_code = generate_viz_code(
            query=retry_query,
            columns=columns,
            dtypes=dtypes,
            sample_rows=sample_rows,
            library=req.library,
            model=req.ollama_model,
        )
        result = run_in_sandbox(
            csv_bytes=csv_bytes,
            generated_code=generated_code,
            library=req.library,
        )

    return VisualizeResponse(
        success=result["success"],
        library=req.library,
        generated_code=generated_code,
        image_base64=result.get("image_base64"),
        plotly_json=result.get("plotly_json"),
        stdout=result.get("stdout"),
        error=result.get("error"),
    )
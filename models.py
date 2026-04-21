from pydantic import BaseModel, Field
from typing import Literal, Optional


class VisualizeRequest(BaseModel):
    """
    User sends their data + a natural language query.
    data_json: the DataFrame serialized as JSON (orient='records')
    query: e.g. "show me a bar chart of sales by region"
    library: preferred viz library
    """
    data_json: list[dict] = Field(
        ...,
        description="List of row dicts — output of df.to_dict(orient='records')",
        example=[
            {"region": "North", "sales": 120},
            {"region": "South", "sales": 95},
        ],
    )
    query: str = Field(
        ...,
        description="Natural language description of the chart you want",
        example="Show a bar chart of sales by region with a title",
    )
    library: Literal["matplotlib", "plotly"] = Field(
        default="plotly",
        description="Which visualization library to use",
    )
    ollama_model: str = Field(
        default="gpt-oss:20b",
        description="Ollama model to use for code generation",
    )


class VisualizeResponse(BaseModel):
    success: bool
    library: str
    generated_code: str
    # For matplotlib: base64-encoded PNG
    image_base64: Optional[str] = None
    # For plotly: JSON that can be passed to Plotly.js
    plotly_json: Optional[str] = None
    stdout: Optional[str] = None
    error: Optional[str] = None
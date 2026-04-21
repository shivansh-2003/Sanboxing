"""
example_client.py — demonstrates how to call the visualization API.

Run the server first:
    uvicorn main:app --reload

Then run this script:
    python example_client.py
"""
import json
import os
import tempfile
import webbrowser
import requests

API_BASE = "http://localhost:8000/api/v1"

# ── Sample dataset ─────────────────────────────────────────────────────────────
sales_data = [
    {"month": "Jan", "region": "North", "sales": 12400, "units": 320},
    {"month": "Jan", "region": "South", "sales":  9800, "units": 210},
    {"month": "Feb", "region": "North", "sales": 15200, "units": 380},
    {"month": "Feb", "region": "South", "sales": 11300, "units": 260},
    {"month": "Mar", "region": "North", "sales": 13700, "units": 340},
    {"month": "Mar", "region": "South", "sales": 14100, "units": 310},
    {"month": "Apr", "region": "North", "sales": 16800, "units": 420},
    {"month": "Apr", "region": "South", "sales": 12900, "units": 295},
]


def demo_plotly():
    print("=" * 60)
    print("DEMO 1: Plotly grouped bar chart")
    print("=" * 60)

    payload = {
        "data_json": sales_data,
        "query": "Create a grouped bar chart comparing sales by month for North and South regions. Add a title 'Monthly Sales by Region'.",
        "library": "plotly",
        "ollama_model": "gpt-oss:20b",
    }

    resp = requests.post(f"{API_BASE}/visualize/retry", json=payload)
    resp.raise_for_status()
    data = resp.json()

    print(f"Success: {data['success']}")
    print(f"\n--- Generated Code ---\n{data['generated_code']}\n")

    if data["success"] and data["plotly_json"]:
        html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
</head>
<body>
  <div id="chart" style="width:100%;height:100vh;"></div>
  <script>
    var fig = {data["plotly_json"]};
    Plotly.newPlot('chart', fig.data, fig.layout);
  </script>
</body>
</html>"""
        tmp = tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w")
        tmp.write(html)
        tmp.close()
        webbrowser.open(f"file://{tmp.name}")
        print(f"✅ Chart opened in browser")
    else:
        print(f"❌ Error: {data.get('error')}")


def demo_matplotlib():
    print("\n" + "=" * 60)
    print("DEMO 2: Matplotlib line chart")
    print("=" * 60)

    # Aggregate sales per month across both regions
    agg_data = [
        {"month": "Jan", "total_sales": 22200},
        {"month": "Feb", "total_sales": 26500},
        {"month": "Mar", "total_sales": 27800},
        {"month": "Apr", "total_sales": 29700},
    ]

    payload = {
        "data_json": agg_data,
        "query": "Plot a line chart of total_sales over month. Use markers on each point. Title: 'Total Monthly Sales'. Color the line teal.",
        "library": "matplotlib",
        "ollama_model": "llama3.2",
    }

    resp = requests.post(f"{API_BASE}/visualize/retry", json=payload)
    resp.raise_for_status()
    data = resp.json()

    print(f"Success: {data['success']}")
    print(f"\n--- Generated Code ---\n{data['generated_code']}\n")

    if data["success"] and data["image_base64"]:
        print(f"✅ Chart received ({len(data['image_base64'])} base64 chars)")
    else:
        print(f"❌ Error: {data.get('error')}")


if __name__ == "__main__":
    demo_plotly()
    demo_matplotlib()
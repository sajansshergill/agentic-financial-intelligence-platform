# 🚀 Agentic Financial Intelligence Platform (AFIP)
### An Enterprise-Grade AI Agentic System for Financial Analytics, Forecasting & Intelligent Decision Support

![agentic-financial-intelligence-platform demo](docs/demo.gif)

## The console

AFIP ships with an interactive Streamlit console (`app/dashboard.py`) that runs
the platform's own logic standalone — it loads the committed star-schema CSVs
when present and otherwise regenerates the exact deterministic dataset from
`src/pipelines/generate_synthetic_data.py` (seed 7):

- **Live sidebar filters** — date range, companies, cost centers, products, an
  anomalies-only toggle and a minimum-revenue threshold; every chart, table
  and KPI re-renders instantly.
- **KPI cards with deltas** — revenue vs. the prior equal-length period, total
  cost (COGS + opex), margin, anomaly events and total variance.
- **Animated charts** — Plotly `animation_frame` views: monthly revenue by
  company and variance components by quarter, both playable.
- **3D finance space** — a rotatable `Scatter3d` of daily company × cost-center
  totals in date × revenue × cost space, plus a cost-center × month
  **variance surface** terrain (drag to orbit, scroll to zoom).
- **Agent workflow, live** — the five agents run in pandas on the filtered
  data: quarterly KPI rollup (Data Retrieval), variance flagging at 1.6× the
  median (Anomaly), QoQ cost drill-down (Root Cause), a Welch t-test (Stats
  Validation) and the executive narrative (Explanation).
- **Anomaly explorer** — the injected anomaly events (spiked COGS / opex /
  usage variance) as a revenue-vs-COGS bubble chart, by month, with the
  underlying rows.
- **Dark UI** — gradient hero header, glass KPI cards and a custom dark
  theme (`.streamlit/config.toml` + inline CSS).

Run it with: `streamlit run app/dashboard.py`

## 📌 Overview
The **Agentic Financial Intelligence Platform (AFIP)** is a production-style, multi-agent AI system that analyzes enterprise finacial data to automatically:
- Detect cost and revenue anomalies
- Perform variance decomposition
- Forecast future financial performance
- Generate executive-level explanations
- Provide decision-ready recommendations

This project simulates the type of AI-powered analytics platform used by Fortune 500 companies and aligns directly with modern enterprise AI stacks built using agentic workflows, cloud-native data pipelines, and applied machine learning.

## 🎯 Business Problem
Enterprise finance and operations teams often face:
- Fragmented financial dashboards
- Manual root-casue investigations
- Delayed anomaly detection
- Static reporting pipelines
- Limited explanability in ML systems

AFIP transforms this workflow into an intelligent, agent-driven system capable of:
>> “Understanding the question, retrieving the data, running statistical tests, detecting anomalies, and generating explainable business insights — automatically.”

## 🧠 Core Capabilities
### 1️⃣ Financial Data Intelligence
- Revenue, cost, and variance modeling
- Manufacturing variance decomposition
- KPI tracking across periods (QoQ / YoY)

### 2️⃣ Forecasting Engine
- Time series forecasting (ARIMA / Prophet / LSTM)
- Baseline projection modeling
- MAPE / RMSE evaluation tracking

### 3️⃣ Anomaly Detection
- Isolation Forest-based anomaly scoring
- Statistical threshold detection
- Residual analysis on forecast deviations

### 4️⃣ Multi-Agent AI Workflow
Build using a LangChain-style architecture:
| Agent                | Responsibility               |
| -------------------- | ---------------------------- |
| Data Retrieval Agent | Executes SQL queries         |
| Forecast Agent       | Generates projections        |
| Anomaly Agent        | Flags statistical deviations |
| Variance Agent       | Decomposes cost drivers      |
| Explanation Agent    | Produces executive summaries |
| Monitoring Agent     | Logs performance metrics     |

This system can answer:
>> “Why did Q4 manufacturing costs increase by 12%?”
By:
1. Retrieving relevant data
2. Running statistical comparisons
3. Identifying price/usage/mix drivers
4. Detecting anomalies
5. Generating a structured executive explanation

## 🏗️ System Architecture

### Data Layer
- Synthetuc enterprise financial dataset
- Stored in Parquet and SQL warehouse (Postgres / Snowflake-style schema)
- Star schema with fact and dimension tables

### ML Layer
- Forecating models
- Anomaly detection models
- Statistical validation framework

### Agentic Layer
- Tool-based agent orchestration
- Modular task routing
- Observability logging

### API Layer
- FastAPI interface
- Query-to-insight pipeline
- Structured JSON responses

## 🧮 Mathematical & Statistical Foundations
This project emphasizes mathematical rigor alongside engineering quality.

### Variance Decomposition
Total Variance = Price Variance + Usage Variance + Mix Variance

### Hypothesis Testing
- Two-sample t-tests
- Distribution shift analysis

### Time Series Modeling
- ARIMA / Prophet
- Residual analysis

### Model Evaluation
- MAPE
- RMSE
- Precision / Recall (anomaly detection)

## 🛠️ Tech Stack
### Languages
- Python
- SQL

### ML & AI
- scikit-learn
- statsmodels / Prophet
- LangChain
- LLM integration (Bedrock-style simulation)

### Data
- Postgres (local)
- Parquet lakehouse
- Pandas

### Infrastructure
- Docker
- FastAPI
- Modular production architecture

### Monitoring
- Structure logging
- Evaluation metrics tracking

## 📂 Project Structure
<img width="190" height="510" alt="image" src="https://github.com/user-attachments/assets/500ad991-1dc1-4cdb-8fff-eab9928315be" />

## 🔄 Example Workflow
User Query:
Why did Q4 cost increase significantly compared to Q3?

System Flow:
1. SQL retrieval of cost metrics
2. Variance decomposition
3. Hypothesis testing
4. Anomaly detection
5. Executive summary generation

Output:
- Root cause explanation
- Statistical evidence
- Forecasted trend
- Recmmended actions

## 📊 Evaluation & Monitoring
The platform tracks:
- Model accuracy (MAPE / RMSE)
- Anomaly detection precision
- Agent tool usage
- Data quality metrics
- Drift detection indicators

All metrics are logged for auditability and reproducibility.

## 🧪 Real-World Data Simulation
To mimic enterprise complexity:
- Missing value injected
- Outliers added
- Structural breaks simulated
- Seasonality patters embedded
- Noise introduced into cost components

## 🚀 Why This Project Matters
This project demonstrates:
- Enterprise AI system design
- Statistical depth
- Production-quality engineering
- Agentic workflow architecture
- Cloud-native thinking
- Cross-functional collaboration mindset

It goes beyond notebooks and prototypes - it reflects a scalable, production-ready AI platform.

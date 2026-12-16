# Tether
**Agentic AI for intentional screen time and phone habit control.**

Tether is a stateful behavioral accountability agent built with **LangGraph** and **Streamlit**. Rather than relying on rigid app blockers, Tether combines structured commitment contracts, human-in-the-loop (HITL) friction during limit breaches, and post-session habit drift simulation to help users stay accountable to their focus goals.

## Key Features
- **Commitment Contract Controls:** Configure screen-time limits, focus windows, and personal accountability rules before starting a session.
- **Stateful Graph Execution (`LangGraph`):** Orchestrates monitoring, breach evaluation, and intervention loops as a directed state graph.
- **Persistent Memory (`SqliteSaver`):** Checkpoints session state and contract history to a local SQLite database so progress persists across app restarts.
- **Human-in-the-Loop (HITL) Breach Interrupt:** Pauses execution on a threshold breach to trigger an interactive `ExcuseEvaluation` gate, requiring the user to justify an override before proceeding.
- **Post-Session Drift Simulator:** Models behavioral drift after a focus session ends to evaluate long-term habit retention and relapse risk.
- **Adaptive UI:** Custom-styled Streamlit interface complete with a sun/moon light/dark theme toggle.

## Tech Stack
- **Orchestration & State:** LangGraph, LangChain, `SqliteSaver`
- **Frontend:** Streamlit (custom CSS theming)
- **Language:** Python 3.10+

## Getting Started

### 1. Clone the Repository
```bash
git clone [https://github.com/layasp/tether.git](https://github.com/layasp/tether.git)
cd tether
```
```bash
pip install -r requirements.txt
```
create a.env file and add
```bash
GEMINI_API_KEY=your_api_key_here
```
run the application 
```bash
streamlit run app.py
```

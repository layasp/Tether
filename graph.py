from datetime import datetime
import operator
import os
import sqlite3
from typing import Annotated, Literal, Optional, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

load_dotenv()


# ---------------------------------------------------------
# 1. LLM Provider Factory (Gemini, Groq, or Local Ollama)
# ---------------------------------------------------------
def get_llm():
  provider = os.getenv("LLM_PROVIDER", "gemini").lower()
  if provider == "groq":
    from langchain_groq import ChatGroq

    return ChatGroq(model="llama-3.3-70b-versatile", temperature=0.3)
  elif provider == "ollama":
    from langchain_ollama import ChatOllama

    return ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"), temperature=0.3
    )
  else:
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.3)


# ---------------------------------------------------------
# 2. Structured Output & LangGraph State Schema
# ---------------------------------------------------------
class ExcuseEvaluation(BaseModel):
  specificity_score: int = Field(
      ge=1, le=10, description="1=vague/boredom, 10=concrete verifiable task"
  )
  urgency_score: int = Field(
      ge=1, le=10, description="1=can easily wait, 10=time-sensitive utility"
  )
  manipulation_detected: bool = Field(
      description="True if user is rationalizing procrastination or doomscrolling"
  )
  verdict: Literal["APPROVE", "NEGOTIATE_COUNTER", "REJECT_TO_TRIBUNAL"]
  granted_minutes: int = Field(ge=0, le=15)
  critique: str = Field(
      description="Concise explanation of why the excuse passed or failed"
  )


class ContractState(TypedDict):
  messages: Annotated[list, add_messages]

  # Attention Contract settings
  contract_goal: str
  locked_apps: list[str]
  daily_budget_mins: int
  remaining_budget_mins: int
  stake_penalty: str
  contract_active: bool

  # Current Unlock Request
  requested_app: str
  user_excuse: str
  attempt_count: int

  # Parallel Audit Signals (merged via operator.add)
  behavioral_flags: Annotated[list[str], operator.add]
  evaluation: Optional[dict]

  # Session Outcome
  active_unlock_mins: int
  session_status: str  # "PENDING" | "APPROVED" | "COUNTERED" | "TRIBUNAL_PENDING" | "BREACHED" | "HONORED"


# ---------------------------------------------------------
# 3. Parallel Risk Profiler Nodes (Fan-Out)
# ---------------------------------------------------------
def context_pattern_node(state: ContractState) -> dict:
  """Analyzes time-of-day vulnerability, budget scarcity, and retry frequency."""
  flags = []
  hour = datetime.now().hour
  if hour >= 22 or hour <= 5:
    flags.append(
        f"Late-night fatigue window ({hour:02d}:00) — high doomscroll risk."
    )

  rem = state.get("remaining_budget_mins", 0)
  total = state.get("daily_budget_mins", 20)
  if rem <= 0:
    flags.append(
        "Daily recreational budget is completely exhausted (0 mins left)."
    )
  elif rem <= max(5, total * 0.25):
    flags.append(f"Low budget warning: only {rem} of {total} mins remaining.")

  attempts = state.get("attempt_count", 1)
  if attempts > 1:
    flags.append(
        f"Repeated unlock pleading (attempt #{attempts} in current session)."
    )

  if not flags:
    flags.append("Normal daytime context with healthy remaining budget.")
  return {"behavioral_flags": flags}


def goal_alignment_node(state: ContractState) -> dict:
  """Checks whether the requested app conflicts with the user's stated Focus Goal."""
  app = state.get("requested_app", "")
  goal = state.get("contract_goal", "")
  locked = state.get("locked_apps", [])

  if app not in locked:
    return {
        "behavioral_flags": [
            f"{app} is not on the restricted list; low conflict."
        ]
    }
  return {
      "behavioral_flags": [
          f"Conflict check: '{app}' is explicitly locked to protect goal:"
          f" '{goal}'."
      ]
  }


# ---------------------------------------------------------
# 4. Intent Gatekeeper & Tribunal Nodes
# ---------------------------------------------------------
def excuse_grader_node(state: ContractState) -> dict:
  """Uses structured LLM output to grade specificity, urgency, and rationalization."""
  llm = get_llm()
  structured_llm = llm.with_structured_output(ExcuseEvaluation)

  rem = state.get("remaining_budget_mins", 0)
  attempts = state.get("attempt_count", 1)

  system_prompt = (
      "You are Tether, a strict yet fair behavioral Intent Gatekeeper"
      " helping a user beat mobile addiction. Evaluate their request to open a"
      " restricted app.\nRules:\n1. APPROVE (1-5 mins max, never exceeding"
      " remaining_budget_mins) ONLY if the user states a specific, concrete,"
      " time-bound utility task (e.g., 'Get OTP', 'Reply to advisor message"
      " about thesis', 'Download class PDF').\n2. NEGOTIATE_COUNTER if the"
      " excuse is vague ('just checking', 'bored', 'take a break') and"
      " remaining_budget_mins > 0 and attempt_count < 2.\n3. REJECT_TO_TRIBUNAL"
      " if remaining_budget_mins <= 0, OR if attempt_count >= 2 with weak"
      " justification, OR if they demand a long binge session."
  )

  user_prompt = (
      f"Active Focus Goal: {state['contract_goal']}\n"
      f"Requested App: {state['requested_app']}\n"
      f"Remaining Daily Budget: {rem} minutes\n"
      f"Attempt Number: {attempts}\n"
      f"Parallel Risk Flags: {state.get('behavioral_flags', [])}\n"
      f"User's Stated Reason: \"{state['user_excuse']}\""
  )

  result: ExcuseEvaluation = structured_llm.invoke(
      [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
  )

  # Enforce hard guardrails on LLM decision
  verdict = result.verdict
  mins = min(result.granted_minutes, rem)
  if rem <= 0 and verdict == "APPROVE":
    verdict = "REJECT_TO_TRIBUNAL"
    mins = 0
  elif attempts >= 2 and verdict == "NEGOTIATE_COUNTER":
    verdict = "REJECT_TO_TRIBUNAL"
    mins = 0

  eval_dict = result.model_dump()
  eval_dict["verdict"] = verdict
  eval_dict["granted_minutes"] = mins

  return {
      "evaluation": eval_dict,
      "messages": [
          HumanMessage(
              content=f"[Unlock Request: {state['requested_app']}] {state['user_excuse']}"
          )
      ],
  }


def grant_access_node(state: ContractState) -> dict:
  """Approves micro-session and deducts minutes from daily budget."""
  ev = state["evaluation"]
  mins = max(1, ev["granted_minutes"])
  new_rem = max(0, state["remaining_budget_mins"] - mins)
  reply = (
      f"**Approved for {mins} min(s).** ({ev['critique']})\n\n"
      f"Remaining daily budget: **{new_rem} mins**. Close {state['requested_app']} before the timer runs out to avoid a 1.5x drift penalty!"
  )
  return {
      "remaining_budget_mins": new_rem,
      "active_unlock_mins": mins,
      "session_status": "APPROVED",
      "messages": [AIMessage(content=reply)],
  }


def counter_offer_node(state: ContractState) -> dict:
  """Pushes back on vague excuses and offers a tiny micro-window or offline pivot."""
  llm = get_llm()
  ev = state["evaluation"]
  rem = state["remaining_budget_mins"]
  offer_mins = min(2, rem)

  prompt = (
      "You are Tether, a witty, empathetic digital wellness coach. The user"
      f" wants to open {state['requested_app']} during their focus block"
      f" ('{state['contract_goal']}'). Their excuse was"
      f" '{state['user_excuse']}', which scored {ev['specificity_score']}/10"
      f" on specificity ({ev['critique']}). Push back in 2-3 punchy sentences,"
      " call out the distraction trap gently, and either ask for a concrete"
      f" task or offer a strict {offer_mins}-minute micro-window."
  )
  response = llm.invoke([HumanMessage(content=prompt)])
  return {
      "active_unlock_mins": 0,
      "session_status": "COUNTERED",
      "messages": [AIMessage(content=response.content)],
  }


def tribunal_judge_node(state: ContractState) -> dict:
  """Drafts a formal Contract Breach Warning before hitting the HITL interrupt gate."""
  ev = state["evaluation"]
  warning = (
      "### Attention Contract Tribunal Escalation\n"
      f"Your request to open **{state['requested_app']}** failed gatekeeper review "
      f"(Specificity: `{ev['specificity_score']}/10`, Remaining Budget: `{state['remaining_budget_mins']} mins`).\n\n"
      f"* **Stated Goal at Risk:** {state['contract_goal']}\n"
      f"* **Stake Penalty on Breach:** {state['stake_penalty']}\n\n"
      "Execution is **paused** at the Human-in-the-Loop Stakes Gate. Confirm below whether you want to **Breach Contract** or **Honor Contract**."
  )
  return {
      "active_unlock_mins": 0,
      "session_status": "TRIBUNAL_PENDING",
      "messages": [AIMessage(content=warning)],
  }


def execute_breach_node(state: ContractState) -> dict:
  """Runs ONLY if human explicitly confirms overriding their Attention Contract."""
  msg = (
      f"**Contract Breached.** You overrode the lock on **{state['requested_app']}**. "
      f"Daily budget zeroed out and stake penalty triggered: *{state['stake_penalty']}*."
  )
  return {
      "remaining_budget_mins": 0,
      "contract_active": False,
      "active_unlock_mins": 10,
      "session_status": "BREACHED",
      "messages": [AIMessage(content=msg)],
  }


# ---------------------------------------------------------
# 5. Conditional Routing & Graph Compilation
# ---------------------------------------------------------
def route_verdict(
    state: ContractState,
) -> Literal["grant_access_node", "counter_offer_node", "tribunal_judge_node"]:
  verdict = state["evaluation"]["verdict"]
  if verdict == "APPROVE":
    return "grant_access_node"
  elif verdict == "NEGOTIATE_COUNTER":
    return "counter_offer_node"
  return "tribunal_judge_node"


def build_tether_graph(db_path: str = "attention_contracts.db"):
  conn = sqlite3.connect(db_path, check_same_thread=False)
  checkpointer = SqliteSaver(conn=conn)

  builder = StateGraph(ContractState)

  # Register Nodes
  builder.add_node("context_pattern_node", context_pattern_node)
  builder.add_node("goal_alignment_node", goal_alignment_node)
  builder.add_node("excuse_grader_node", excuse_grader_node)
  builder.add_node("grant_access_node", grant_access_node)
  builder.add_node("counter_offer_node", counter_offer_node)
  builder.add_node("tribunal_judge_node", tribunal_judge_node)
  builder.add_node("execute_breach_node", execute_breach_node)

  # Parallel Fan-Out from START -> Join at excuse_grader_node
  builder.add_edge(START, "context_pattern_node")
  builder.add_edge(START, "goal_alignment_node")
  builder.add_edge("context_pattern_node", "excuse_grader_node")
  builder.add_edge("goal_alignment_node", "excuse_grader_node")

  # Conditional Routing based on Pydantic ExcuseEvaluation
  builder.add_conditional_edges(
      "excuse_grader_node",
      route_verdict,
      {
          "grant_access_node": "grant_access_node",
          "counter_offer_node": "counter_offer_node",
          "tribunal_judge_node": "tribunal_judge_node",
      },
  )

  builder.add_edge("grant_access_node", END)
  builder.add_edge("counter_offer_node", END)
  builder.add_edge("tribunal_judge_node", "execute_breach_node")
  builder.add_edge("execute_breach_node", END)

  # Compile with SqliteSaver & HITL interrupt before breaking the contract
  return builder.compile(
      checkpointer=checkpointer,
      interrupt_before=["execute_breach_node"],
  )
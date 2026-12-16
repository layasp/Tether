from datetime import date
from graph import build_tether_graph
import streamlit as st

st.set_page_config(
    page_title="Tether — Agentic Intent Gatekeeper", layout="wide"
)

# ---------------------------------------------------------
# 1. Initialize Theme State BEFORE Applying Native Theme
# ---------------------------------------------------------
if "theme" not in st.session_state:
  st.session_state.theme = "day"  # Options: "day" | "dark"


def apply_native_theme(theme: str):
  if theme == "dark":
    st._config.set_option("theme.base", "dark")
    st._config.set_option("theme.primaryColor", "#38BDF8")
    st._config.set_option("theme.backgroundColor", "#0F172A")
    st._config.set_option("theme.secondaryBackgroundColor", "#1E293B")
    st._config.set_option("theme.textColor", "#F8FAFC")
  else:
    st._config.set_option("theme.base", "light")
    st._config.set_option("theme.primaryColor", "#0284C7")
    st._config.set_option("theme.backgroundColor", "#F8FAFC")
    st._config.set_option("theme.secondaryBackgroundColor", "#F1F5F9")
    st._config.set_option("theme.textColor", "#0F172A")


apply_native_theme(st.session_state.theme)


# ---------------------------------------------------------
# 2. Graph & Helper Setup
# ---------------------------------------------------------
@st.cache_resource
def get_compiled_graph():
  return build_tether_graph("tether_contracts.db")


graph = get_compiled_graph()


def extract_text(content) -> str:
  if isinstance(content, str):
    return content
  if isinstance(content, list):
    return "".join(
        block.get("text", "")
        for block in content
        if isinstance(block, dict) and block.get("type") == "text"
    )
  return str(content)


# ---------------------------------------------------------
# 3. Session State Initialization
# ---------------------------------------------------------
if "thread_id" not in st.session_state:
  st.session_state.thread_id = f"contract_{date.today().isoformat()}_v1"
if "contract_goal" not in st.session_state:
  st.session_state.contract_goal = (
      "Complete M.Tech Agentic AI project prototype"
  )
if "locked_apps" not in st.session_state:
  st.session_state.locked_apps = [
      "Instagram",
      "YouTube",
      "X (Twitter)",
      "Reddit",
  ]
if "daily_budget" not in st.session_state:
  st.session_state.daily_budget = 15
if "remaining_budget" not in st.session_state:
  st.session_state.remaining_budget = 15
if "stake_penalty" not in st.session_state:
  st.session_state.stake_penalty = "Forfeit evening leisure & do 30 pushups"
if "selected_app" not in st.session_state:
  st.session_state.selected_app = "Instagram"
if "attempt_count" not in st.session_state:
  st.session_state.attempt_count = 1
if "saved_streaks" not in st.session_state:
  st.session_state.saved_streaks = 0

config = {
    "configurable": {"thread_id": st.session_state.thread_id},
    "metadata": {"thread_id": st.session_state.thread_id},
    "run_name": "tether_gatekeeper_turn",
}

# ---------------------------------------------------------
# 4. Sidebar: Attention Contract Setup & Sun/Moon Toggle
# ---------------------------------------------------------
with st.sidebar:
  st.header("Attention Contract Setup")
  goal_input = st.text_input(
      "Primary Focus Goal", value=st.session_state.contract_goal
  )
  apps_input = st.multiselect(
      "Restricted Apps",
      ["Instagram", "YouTube", "X (Twitter)", "Reddit", "WhatsApp"],
      default=st.session_state.locked_apps,
  )
  budget_input = st.slider(
      "Daily Recreational Budget (mins)", 5, 60, st.session_state.daily_budget
  )
  stake_input = st.text_input(
      "Breach Stake / Penalty", value=st.session_state.stake_penalty
  )

  if st.button("Start / Reset Contract", use_container_width=True):
    st.session_state.thread_id = (
        f"contract_{date.today().isoformat()}_{int(st.session_state.saved_streaks + 1)}"
    )
    st.session_state.contract_goal = goal_input
    st.session_state.locked_apps = apps_input
    st.session_state.daily_budget = budget_input
    st.session_state.remaining_budget = budget_input
    st.session_state.stake_penalty = stake_input
    st.session_state.attempt_count = 1
    st.rerun()

  st.divider()
  col_m1, col_m2 = st.columns(2)
  col_m1.metric("Budget Left", f"{st.session_state.remaining_budget}m")
  col_m2.metric("Urges Resisted", st.session_state.saved_streaks)
  st.caption(f"SQLite Thread ID: `{st.session_state.thread_id}`")

  # Bottom Footer: Sun / Moon Theme Toggle
  st.divider()
  _, toggle_col, _ = st.columns([2, 1, 2])
  with toggle_col:
    is_day = st.session_state.theme == "day"
    toggle_label = "🌙" if is_day else "☀️"
    if st.button(
        toggle_label,
        key="theme_toggle_btn",
        use_container_width=True,
        help="Switch between Day and Dark themes",
    ):
      st.session_state.theme = "dark" if is_day else "day"
      st.rerun()

# ---------------------------------------------------------
# 5. Main Layout: Simulated Phone Screen + LangGraph Inspector
# ---------------------------------------------------------
st.title("Tether: Intent & Attention Contract Gatekeeper")
st.caption("Unlock with intent, never on autopilot.")

left_col, right_col = st.columns([1.2, 1])

with left_col:
  st.subheader("1. Simulated Phone Launcher")
  st.info(f"**Active Focus Goal:** {st.session_state.contract_goal}")

  app_cols = st.columns(len(st.session_state.locked_apps) or 1)
  for idx, app_name in enumerate(st.session_state.locked_apps):
    if app_cols[idx].button(f"Open {app_name}", use_container_width=True):
      st.session_state.selected_app = app_name
      st.session_state.attempt_count = 1

  st.markdown(f"#### Gatekeeper Interception: **{st.session_state.selected_app}**")
  excuse = st.text_input(
      "Why do you need to open this app right now, and for how many minutes?",
      placeholder=(
          "e.g., 'Just bored' OR 'Reply to project teammate for 3 mins'"
      ),
  )

  if st.button("Request Unlock", type="primary"):
    if not excuse.strip():
      st.warning(
          "State your intent first—Tether doesn't accept silent opens."
      )
    else:
      initial_input = {
          "contract_goal": st.session_state.contract_goal,
          "locked_apps": st.session_state.locked_apps,
          "daily_budget_mins": st.session_state.daily_budget,
          "remaining_budget_mins": st.session_state.remaining_budget,
          "stake_penalty": st.session_state.stake_penalty,
          "contract_active": True,
          "requested_app": st.session_state.selected_app,
          "user_excuse": excuse,
          "attempt_count": st.session_state.attempt_count,
          "behavioral_flags": [],
      }
      with st.spinner("Running Parallel Risk Audit & Grading Intent..."):
        result = graph.invoke(initial_input, config=config)

      st.session_state.remaining_budget = result.get(
          "remaining_budget_mins", st.session_state.remaining_budget
      )
      st.session_state.attempt_count += 1

  snap = graph.get_state(config)
  vals = snap.values if snap else {}

  if vals.get("messages"):
    st.divider()
    st.subheader("2. Gatekeeper Decision & Negotiation")
    last_msg = vals["messages"][-1]
    st.markdown(extract_text(last_msg.content))

  if snap and snap.next == ("execute_breach_node",):
    st.error(
        "HITL INTERRUPT ACTIVE: Execution paused before `execute_breach_node`."
    )
    c1, c2 = st.columns(2)
    if c1.button(
        "Honor Contract (Walk Away +1 Streak)",
        type="primary",
        use_container_width=True,
    ):
      graph.update_state(
          config,
          {"session_status": "HONORED"},
          as_node="execute_breach_node",
      )
      st.session_state.saved_streaks += 1
      st.session_state.attempt_count = 1
      st.success("Contract honored! Impulse defeated.")
      st.rerun()

    if c2.button(
        "CONFIRM BREACH (Trigger Stake)", use_container_width=True
    ):
      resumed = graph.invoke(None, config=config)
      st.session_state.remaining_budget = resumed.get(
          "remaining_budget_mins", 0
      )
      st.rerun()

  if (
      vals.get("session_status") == "APPROVED"
      and vals.get("active_unlock_mins", 0) > 0
  ):
    st.divider()
    st.subheader("3. Post-Session Drift Simulator")
    granted = vals["active_unlock_mins"]
    actual_used = st.slider(
        f"Simulate actual minutes spent inside {vals.get('requested_app')}"
        f" (Approved: {granted}m)",
        min_value=1,
        max_value=20,
        value=granted,
    )
    if st.button("Log Session End"):
      drift = max(0, actual_used - granted)
      if drift > 0:
        penalty = int(round(drift * 1.5))
        st.session_state.remaining_budget = max(
            0, st.session_state.remaining_budget - penalty
        )
        st.warning(
            f"Drift detected (+{drift}m over limit)! Applied 1.5x penalty"
            f" (-{penalty}m). Budget left:"
            f" {st.session_state.remaining_budget}m."
        )
      else:
        st.session_state.saved_streaks += 1
        st.success("Closed on time! Zero drift penalty.")

with right_col:
  st.subheader("Live LangGraph State & Trace Inspector")
  if vals:
    st.markdown("**Parallel Risk Flags (`operator.add`):**")
    for flag in vals.get("behavioral_flags", []):
      st.markdown(f"- {flag}")

    if vals.get("evaluation"):
      st.markdown("**Structured `ExcuseEvaluation` (Pydantic):**")
      st.json(vals["evaluation"])

    st.markdown(f"**Next Queued Node (`snap.next`):** `{snap.next}`")

    history = list(graph.get_state_history(config))
    st.caption(f"Total SQLite Checkpoints in Thread: **{len(history)}**")
  else:
    st.info(
        "Tap an app on the left and submit a reason to inspect live LangGraph"
        " supersteps."
    )
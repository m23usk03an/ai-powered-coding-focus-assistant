import re
import streamlit as st
from datetime import datetime
from langchain_ollama import OllamaLLM
from main import (
    start_focus_session,
    end_focus_session,
    pomodoro_plan,
    add_task,
    list_tasks,
    complete_task,
    log_distraction,
    distraction_summary,
    log_reflection,
    daily_summary,
    focus_stats,
    current_session_end,
)

# ---------- Page setup ----------
st.set_page_config(page_title="Focus Assistant", layout="wide")
st.title("🧠 Focus Assistant for Coding")
st.caption("Use the menu on the left to switch between Chat, Focus, Tasks, Distractions, and Reflection.")

# ---------- LLM helper (cached) ----------
@st.cache_resource
def get_llm():
    return OllamaLLM(model="qwen2.5:3b")


def call_llm(prompt: str) -> str:
    llm = get_llm()
    return llm.invoke(prompt)


# ---------- Simple math detector ----------
def try_simple_math(text: str):
    """
    If text looks like a simple arithmetic question, return result as string.
    Supports +, -, *, / with two numbers.
    Otherwise return None.
    """
    t = text.lower().strip()

    # Replace words with symbols
    t = t.replace("plus", "+").replace("add", "+")
    t = t.replace("minus", "-").replace("subtract", "-")
    t = t.replace("times", "*").replace("multiply", "*")
    t = t.replace("x", "*")
    t = t.replace("divide", "/").replace("divided by", "/")

    m = re.search(r"(-?\d+(\.\d+)?)\s*([\+\-\*/])\s*(-?\d+(\.\d+)?)", t)
    if not m:
        return None

    a = float(m.group(1))
    op = m.group(3)
    b = float(m.group(4))

    try:
        if op == "+":
            result = a + b
        elif op == "-":
            result = a - b
        elif op == "*":
            result = a * b
        elif op == "/":
            if b == 0:
                return "Division by zero is not allowed."
            result = a / b
        else:
            return None
    except Exception:
        return None

    if result.is_integer():
        result_str = str(int(result))
    else:
        result_str = str(result)

    return f"The answer is {result_str}."


# ---------- Chat history ----------
if "messages" not in st.session_state:
    st.session_state.messages = []

# ---------- Status banner ----------
if current_session_end is not None:
    remaining = current_session_end - datetime.now()
    mins_left = max(0, int(remaining.total_seconds() // 60))
    st.info(f"🟢 Focus session running – about {mins_left} minute(s) left.")
else:
    st.warning("🔴 No active focus session. Open the Focus session page from the left menu to start one.")

st.divider()

# ================== SIDEBAR MENU ==================
menu_choice = st.sidebar.radio(
    "Navigation",
    ["💬 Chat", "⏱ Focus session", "🕒 Pomodoro", "✅ Tasks", "⚠️ Distractions", "🧠 Reflection"],
)

# ================== MAIN CONTENT ==================

# ---- Chat page ----
if menu_choice == "💬 Chat":
    st.subheader("Chat with your focus coach")

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    user_input = st.chat_input("Ask anything about coding or focus")
    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        math_answer = try_simple_math(user_input)
        if math_answer is not None:
            reply = math_answer
        else:
            reply = call_llm(
                "You are my personal focus coach and coding mentor. "
                "Answer clearly in 3–5 short sentences: " + user_input
            )

        st.session_state.messages.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)

# ---- Focus session page ----
elif menu_choice == "⏱ Focus session":
    st.subheader("Focus session")

    focus_minutes = st.number_input("Focus minutes", 5, 120, 25, 5)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Start session"):
            st.success(start_focus_session(focus_minutes))
    with c2:
        if st.button("End session"):
            st.info(end_focus_session())

    st.markdown("### Today’s Focus Overview")
    stats_text = focus_stats()
    if "No focus sessions" in stats_text:
        st.write("No sessions logged yet.")
    else:
        lines = stats_text.splitlines()
        totals = {
            line.split(":", 1)[0]: line.split(":", 1)[1].strip()
            for line in lines
            if ":" in line
        }
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Sessions", totals.get("Sessions", "?"))
        c2.metric("Completed", totals.get("Completed", "?"))
        c3.metric("Minutes", totals.get("Total focused minutes", "?"))
        c4.metric("Avg distractions", totals.get("Avg distractions per session", "?"))

# ---- Pomodoro page ----
elif menu_choice == "🕒 Pomodoro":
    st.subheader("Pomodoro planner")

    total_plan = st.number_input("Total time (min)", 15, 240, 120, 15)
    focus_len = st.number_input("Focus length (min)", 10, 60, 25, 5)
    break_len = st.number_input("Short break (min)", 3, 20, 5, 1)
    if st.button("Generate Pomodoro plan"):
        st.write(pomodoro_plan(total_plan, focus=focus_len, short_break=break_len))

# ---- Tasks page ----
elif menu_choice == "✅ Tasks":
    st.subheader("Tasks")

    new_task = st.text_input("New task")
    tcol1, tcol2 = st.columns([2, 1])
    with tcol1:
        if st.button("Add task"):
            if new_task:
                st.success(add_task(new_task))
            else:
                st.warning("Type a task first.")
    with tcol2:
        complete_index = st.number_input("Complete task #", min_value=1, step=1, value=1)
        if st.button("Complete"):
            st.info(complete_task(int(complete_index)))

    st.markdown("### Current tasks")
    st.write(list_tasks())

# ---- Distractions page ----
elif menu_choice == "⚠️ Distractions":
    st.subheader("Distractions")

    reason = st.text_input("What distracted you?")
    if st.button("Log distraction"):
        if reason:
            st.warning(log_distraction(reason))
        else:
            st.warning("Type a reason first.")

    if st.button("Show distraction log"):
        st.write(distraction_summary())

# ---- Reflection page ----
elif menu_choice == "🧠 Reflection":
    st.subheader("Reflection")

    good = st.text_input("What went well?")
    hard = st.text_input("What was hard?")
    next_step = st.text_input("Next step?")
    if st.button("Save reflection"):
        if good or hard or next_step:
            st.success(log_reflection(good, hard, next_step))
        else:
            st.warning("Fill at least one field.")

    if st.button("Show daily summary"):
        st.write(daily_summary())

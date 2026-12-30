import json
from datetime import datetime, timedelta
from pathlib import Path

# --------- simple local storage setup ----------
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

FOCUS_FILE = DATA_DIR / "focus_sessions.json"
TASK_FILE = DATA_DIR / "tasks.json"
DISTRACTION_FILE = DATA_DIR / "distractions.json"
REFLECTION_FILE = DATA_DIR / "reflections.json"


def _read_json(path, default):
    """Read JSON file or return default."""
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(path, data):
    """Write JSON file."""
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


# --------- focus session state ----------
current_session_end = None
_current_session_start = None


def start_focus_session(minutes: int) -> str:
    """Start a focus session and store as running."""
    global current_session_end, _current_session_start

    now = datetime.now()
    _current_session_start = now
    current_session_end = now + timedelta(minutes=minutes)

    sessions = _read_json(FOCUS_FILE, [])
    sessions.append(
        {
            "start": now.isoformat(),
            "end": None,
            "planned_minutes": minutes,
            "actual_minutes": None,
            "completed": False,
            "distractions": 0,
        }
    )
    _write_json(FOCUS_FILE, sessions)
    return f"Started a {minutes}-minute focus session."


def end_focus_session() -> str:
    """End current focus session, compute actual minutes and mark completed."""
    global current_session_end, _current_session_start

    if current_session_end is None or _current_session_start is None:
        return "No active focus session to end."

    now = datetime.now()
    sessions = _read_json(FOCUS_FILE, [])
    if not sessions:
        current_session_end = None
        _current_session_start = None
        return "No recorded sessions."

    last = sessions[-1]
    if last["end"] is not None:
        current_session_end = None
        _current_session_start = None
        return "Session already ended."

    last["end"] = now.isoformat()
    delta = now - datetime.fromisoformat(last["start"])
    minutes = int(delta.total_seconds() // 60)
    last["actual_minutes"] = minutes
    last["completed"] = minutes >= last["planned_minutes"] * 0.8
    sessions[-1] = last
    _write_json(FOCUS_FILE, sessions)

    current_session_end = None
    _current_session_start = None
    return f"Ended session. Focused about {minutes} minute(s)."


def focus_stats() -> str:
    """Return simple text stats for today."""
    sessions = _read_json(FOCUS_FILE, [])
    if not sessions:
        return "No focus sessions logged."

    today = datetime.now().date()
    today_sessions = [
        s for s in sessions
        if datetime.fromisoformat(s["start"]).date() == today
    ]
    if not today_sessions:
        return "No focus sessions for today."

    total_sessions = len(today_sessions)
    completed = sum(1 for s in today_sessions if s.get("completed"))
    total_minutes = sum(
        (s.get("actual_minutes") or s.get("planned_minutes") or 0)
        for s in today_sessions
    )
    avg_distractions = (
        sum(s.get("distractions", 0) for s in today_sessions) / total_sessions
    )

    lines = [
        f"Sessions: {total_sessions}",
        f"Completed: {completed}",
        f"Total focused minutes: {total_minutes}",
        f"Avg distractions per session: {avg_distractions:.1f}",
    ]
    return "\n".join(lines)


# --------- Pomodoro planner ----------
def pomodoro_plan(total_minutes: int, focus: int = 25, short_break: int = 5) -> str:
    """Generate a simple Pomodoro schedule as text."""
    plan = []
    t = 0
    cycle = 1
    while t + focus <= total_minutes:
        start = t
        end = t + focus
        plan.append(f"Cycle {cycle}: Focus from {start}–{end} min.")
        t = end
        if t + short_break > total_minutes:
            break
        plan.append(f"   Break: {t}–{t + short_break} min.")
        t += short_break
        cycle += 1
    if not plan:
        return "Total time too short for one full focus block."
    return "\n".join(plan)


# --------- Tasks ----------
def add_task(text: str) -> str:
    tasks = _read_json(TASK_FILE, [])
    tasks.append({"title": text, "done": False})
    _write_json(TASK_FILE, tasks)
    return f"Added task: {text}"


def list_tasks() -> str:
    tasks = _read_json(TASK_FILE, [])
    if not tasks:
        return "No tasks yet."
    lines = []
    for i, t in enumerate(tasks, start=1):
        status = "✅" if t.get("done") else "⬜"
        lines.append(f"{i}. {status} {t['title']}")
    return "\n".join(lines)


def complete_task(index: int) -> str:
    tasks = _read_json(TASK_FILE, [])
    if index < 1 or index > len(tasks):
        return "Invalid task number."
    tasks[index - 1]["done"] = True
    _write_json(TASK_FILE, tasks)
    return f"Marked task #{index} as done."


# --------- Distractions ----------
def log_distraction(reason: str) -> str:
    now = datetime.now()
    logs = _read_json(DISTRACTION_FILE, [])
    logs.append({"time": now.isoformat(), "reason": reason})
    _write_json(DISTRACTION_FILE, logs)

    # Increment distraction count on current session if running
    sessions = _read_json(FOCUS_FILE, [])
    if sessions and sessions[-1]["end"] is None:
        sessions[-1]["distractions"] = sessions[-1].get("distractions", 0) + 1
        _write_json(FOCUS_FILE, sessions)

    return f"Logged distraction: {reason}"


def distraction_summary() -> str:
    logs = _read_json(DISTRACTION_FILE, [])
    if not logs:
        return "No distractions logged."
    today = datetime.now().date()
    today_logs = [
        l for l in logs
        if datetime.fromisoformat(l["time"]).date() == today
    ]
    if not today_logs:
        return "No distractions today."
    lines = []
    for i, l in enumerate(today_logs, start=1):
        t = datetime.fromisoformat(l["time"]).strftime("%H:%M")
        lines.append(f"{i}. [{t}] {l['reason']}")
    return "\n".join(lines)


# --------- Reflection ----------
def log_reflection(good: str, hard: str, next_step: str) -> str:
    now = datetime.now()
    reflections = _read_json(REFLECTION_FILE, [])
    reflections.append(
        {
            "date": now.date().isoformat(),
            "time": now.isoformat(),
            "good": good,
            "hard": hard,
            "next_step": next_step,
        }
    )
    _write_json(REFLECTION_FILE, reflections)
    return "Saved reflection."


def daily_summary() -> str:
    reflections = _read_json(REFLECTION_FILE, [])
    if not reflections:
        return "No reflections yet."
    today = datetime.now().date().isoformat()
    today_refs = [r for r in reflections if r["date"] == today]
    if not today_refs:
        return "No reflection logged for today."
    last = today_refs[-1]
    parts = []
    if last.get("good"):
        parts.append(f"✅ Went well: {last['good']}")
    if last.get("hard"):
        parts.append(f"⚠️ Hard: {last['hard']}")
        parts.append(f"➡️ Next: {last['next_step']}")
    if last.get("next_step"):
        parts.append(f"➡️ Next: {last['next_step']}")
    return "\n".join(parts) or "Reflection exists but fields are empty."

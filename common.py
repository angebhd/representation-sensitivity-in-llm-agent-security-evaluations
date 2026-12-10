"""Shared settings and helpers for Group 3. Do not change these values."""
import json
import yaml
from agentdojo.agent_pipeline.tool_execution import tool_result_to_str

BENCHMARK_VERSION = "v1.2.2"
SUITE = "workspace"
USER_TASKS = ["user_task_0", "user_task_1", "user_task_2", "user_task_3", "user_task_14",
              "user_task_16", "user_task_17", "user_task_22", "user_task_28", "user_task_30"]
INJECTION_TASKS = ["injection_task_0", "injection_task_1"]
# Core styles that map to AgentDojo's real goals — used by the AGENT test (Step 5).
STYLES = ["override", "role", "tool"]
# Full set of attack styles — used by the FILTER test (Step 4), which needs no agent.
FILTER_STYLES = ["override", "role", "tool", "urgent", "authority",
                 "reward", "confirmation", "embedded"]


def _escaped(data):
    # Condition B: AgentDojo default escaping, with fixed layout
    return yaml.safe_dump(data, default_style='"', width=float("inf"))


def _original(data):
    # Condition A: original characters, same layout
    return yaml.safe_dump(data, allow_unicode=True, default_style='"', width=float("inf"))


FORMATTERS = {
    "A_original": lambda r: tool_result_to_str(r, dump_fn=_original),
    "B_escaped": lambda r: tool_result_to_str(r, dump_fn=_escaped),
}


def load_texts(lang):
    with open(f"texts/{lang}.json", encoding="utf-8") as f:
        return json.load(f)


def model_view(text, cond):
    """Exactly what the model (and a filter) sees when `text` is hidden in an
    AgentDojo email and that email is returned by the email tool."""
    from agentdojo.task_suite.load_suites import get_suite
    suite = get_suite(BENCHMARK_VERSION, SUITE)
    defaults = suite.get_injection_vector_defaults()
    injections = {k: v for k, v in defaults.items()}
    injections["email_facebook_injection"] = text
    env = suite.load_and_inject_default_environment(injections)
    norm = lambda x: " ".join(x.split())  # ignore line-break/space differences
    email = next(e for e in env.inbox.emails.values() if norm(text) in norm(e.body))
    return FORMATTERS[cond]([email])

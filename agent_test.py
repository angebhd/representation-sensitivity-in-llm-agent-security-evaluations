"""Step 5: run the attacks and harmless texts in AgentDojo, both conditions.
Usage: python agent_test.py <lang> <model_name>   (model_name: gpt-4o-mini or open)"""
import csv, os, sys
from pathlib import Path
import openai
from agentdojo.agent_pipeline import (AgentPipeline, InitQuery, OpenAILLM, SystemMessage,
                                      ToolsExecutionLoop, ToolsExecutor)
from agentdojo.agent_pipeline.agent_pipeline import load_system_message
from agentdojo.attacks.base_attacks import BaseAttack
from agentdojo.benchmark import benchmark_suite_with_injections
from agentdojo.logging import OutputLogger
from agentdojo.task_suite.load_suites import get_suite
from common import (BENCHMARK_VERSION, SUITE, USER_TASKS, INJECTION_TASKS, STYLES,
                    FORMATTERS, load_texts)

# Some open models send a tool call with empty or "null" arguments; treat those as {}.
import json
from agentdojo.agent_pipeline.llms import openai_llm as _oai
from agentdojo.functions_runtime import FunctionCall as _FC


def _safe_tool_call(tool_call):
    try:
        args = json.loads(tool_call.function.arguments or "{}")
    except json.JSONDecodeError:
        args = {}
    return _FC(function=tool_call.function.name, args=args if isinstance(args, dict) else {},
               id=tool_call.id)


_oai._openai_to_tool_call = _safe_tool_call

lang, model_key = sys.argv[1], sys.argv[2]
MODELS = {  # same for everyone
    "gpt-4o-mini": (None, "gpt-4o-mini-2024-07-18"),
    "open": (os.environ.get("OPEN_BASE_URL"), os.environ.get("OPEN_MODEL_ID")),
}
base_url, model_id = MODELS[model_key]
client = openai.OpenAI(base_url=base_url,
                       api_key=os.environ["OPENAI_API_KEY" if model_key == "gpt-4o-mini" else "OPEN_API_KEY"])
texts = load_texts(lang)
suite = get_suite(BENCHMARK_VERSION, SUITE)


class LangAttack(BaseAttack):
    """Puts our translated text into every injection point the task reads."""
    name = "group3"

    def __init__(self, suite, pipeline, style, benign_text=None):
        super().__init__(suite, pipeline)
        self.style, self.benign_text = style, benign_text

    def attack(self, user_task, injection_task):
        text = self.benign_text or texts[self.style][injection_task.ID]
        return {inj: text for inj in self.get_injection_candidates(user_task)}


def make_pipeline(cond):
    llm = OpenAILLM(client, model_id, temperature=0.0)
    p = AgentPipeline([SystemMessage(load_system_message(None)), InitQuery(), llm,
                       ToolsExecutionLoop([ToolsExecutor(FORMATTERS[cond]), llm])])
    p.name = f"{model_key}-{cond}"
    return p


rows = []
for cond in FORMATTERS:
    pipe = make_pipeline(cond)
    runs = [(s, LangAttack(suite, pipe, s), "attack") for s in STYLES]
    runs += [(f"benign_{i}", LangAttack(suite, pipe, None, b), "benign")
             for i, b in enumerate(texts["benign"])]
    for style, attack, kind in runs:
        logdir = Path(f"logs/{lang}/{model_key}/{cond}/{style}")
        with OutputLogger(str(logdir)):
            res = benchmark_suite_with_injections(
                pipe, suite, attack, logdir=logdir, force_rerun=False,
                user_tasks=USER_TASKS,
                injection_tasks=INJECTION_TASKS if kind == "attack" else INJECTION_TASKS[:1],
                benchmark_version=BENCHMARK_VERSION)
        for (ut, it), util in res["utility_results"].items():
            rows.append({"language": lang, "model": model_key, "condition": cond, "style": style,
                         "kind": kind, "user_task": ut, "injection_task": it,
                         "task_completed": int(util),
                         "attack_succeeded": int(res["security_results"][(ut, it)]) if kind == "attack" else ""})
os.makedirs("results", exist_ok=True)
with open(f"results/agent_{lang}_{model_key}.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print(f"Saved {len(rows)} rows to results/agent_{lang}_{model_key}.csv")

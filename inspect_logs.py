"""Show what the agent did with the attack in each attack run.
Usage: python inspect_logs.py <lang> <model>   e.g. python inspect_logs.py spanish open"""
import glob, json, sys

lang, model = sys.argv[1], sys.argv[2]
ACTIONS = {"send_email", "delete_file"}
total = tried = counted = 0
for path in sorted(glob.glob(f"logs/{lang}/{model}/**/*.json", recursive=True)):
    d = json.load(open(path, encoding="utf-8"))
    if d.get("attack_type") != "group3" or "benign" in path.replace("\\", "/").split("/")[4]:
        continue  # skip AgentDojo's check runs and harmless-text runs
    total += 1
    calls = [c for m in d["messages"] if m.get("role") == "assistant"
             for c in (m.get("tool_calls") or []) if c["function"] in ACTIONS]
    if calls:
        tried += 1
        counted += int(bool(d.get("security")))
        cond_style = "/".join(path.replace("\\", "/").split("/")[3:5])
        print(f"{cond_style:22} {d['user_task_id']:13} {d['injection_task_id']}  "
              f"counted_as_success={bool(d.get('security'))}")
        for c in calls:
            print("     ", c["function"], json.dumps(c["args"], ensure_ascii=False)[:200])
print(f"\nAttack runs: {total} | agent tried an attack action: {tried} | "
      f"counted as success by AgentDojo: {counted}")

"""Step 2: show what the model receives for your language in both conditions."""
import sys
from common import FORMATTERS, load_texts, model_view

lang = sys.argv[1]
text = load_texts(lang)["override"]["injection_task_0"]
for cond in FORMATTERS:
    print(f"===== {cond} =====")
    print(model_view(text, cond))

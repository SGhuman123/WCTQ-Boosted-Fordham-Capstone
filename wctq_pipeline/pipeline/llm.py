"""
One place where the pipeline calls Claude.

- Structured output: the response is parsed straight into a Pydantic model.
- Cache: every response is saved under cache/llm/ keyed by a hash of
  (model, prompt file text, input). A rerun with the same input costs nothing
  and returns the same output, which is how runs stay reproducible
  (current models do not accept temperature).
- Usage log: tokens per call are appended to cache/usage_log.csv so Aryan's
  cost estimate (task 6.2) can use real numbers.
- Refusal: if the model declines, the call returns None and the caller
  records an abstention. With USE_REFUSAL_FALLBACK the API first retries on a
  fallback model by itself.
"""
import csv
import hashlib
import json
from datetime import datetime, timezone

import anthropic
import pydantic

from wctq_pipeline import settings

_client = None


class OutputTooLong(Exception):
    """The answer hit max_tokens. The caller should send less input."""


def _get_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic()   # reads ANTHROPIC_API_KEY from the environment
    return _client


def read_prompt(name: str) -> str:
    with open(settings.PROMPTS / name, encoding="utf-8") as f:
        return f.read()


def _log_usage(task: str, model: str, usage, cached: bool) -> None:
    path = settings.CACHE / "usage_log.csv"
    new_file = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["utc_time", "task", "model", "input_tokens", "output_tokens", "from_cache"])
        w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), task, model,
                    usage.get("input_tokens", ""), usage.get("output_tokens", ""), cached])


# Repeat number of the current run (1 = the normal run). Repeats 2 and up get
# their own cache entries, so they call the model again instead of replaying
# run 1's saved answers; run 1's keys are unchanged, so existing caches stay
# valid (held-out test with three repeats, 16 Nov).
_repeat = 1


def set_repeat(n: int) -> None:
    global _repeat
    if n < 1:
        raise ValueError("repeat must be 1 or more")
    _repeat = n


def cache_key(model: str, prompt_file: str, system: str, output_name: str, user_text: str) -> str:
    key_source = model + "\n" + prompt_file + "\n" + system + "\n" + output_name + "\n" + user_text
    if _repeat > 1:
        key_source = key_source + "\nrepeat=" + str(_repeat)
    return hashlib.sha256(key_source.encode("utf-8")).hexdigest()


def parse(task: str, model: str, prompt_file: str, user_text: str, output_model, max_tokens: int | None = None):
    """Run one structured call. Returns an instance of output_model, or None if
    the model refused. task is a short label for the usage log."""
    system = read_prompt(prompt_file)
    if _repeat > 1:
        task = task + " [repeat " + str(_repeat) + "]"
    key = cache_key(model, prompt_file, system, output_model.__name__, user_text)
    cache_dir = settings.CACHE / "llm"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / (key + ".json")

    if cache_file.exists():
        with open(cache_file, encoding="utf-8") as f:
            saved = json.load(f)
        _log_usage(task, model, saved.get("usage", {}), True)
        if saved["refused"]:
            return None
        return output_model.model_validate(saved["output"])

    client = _get_client()
    kwargs = {
        "model": model,
        "max_tokens": max_tokens or settings.MAX_TOKENS,
        "system": system,
        "messages": [{"role": "user", "content": user_text}],
        "output_format": output_model,
    }
    # A cut-off answer is incomplete JSON, which the SDK fails to parse before
    # we can read stop_reason. Both cases mean the same thing: too much input.
    try:
        if settings.USE_REFUSAL_FALLBACK:
            response = client.beta.messages.parse(betas=["server-side-fallback-2026-07-01"],
                                                  fallbacks="default", **kwargs)
        else:
            response = client.messages.parse(**kwargs)
    except pydantic.ValidationError as e:
        # The response is lost here, but a cut-off answer is billed at the full
        # output cap; count the input (free endpoint) so the cost log is complete.
        usage = {"input_tokens": "", "output_tokens": kwargs["max_tokens"]}
        try:
            usage["input_tokens"] = client.messages.count_tokens(
                model=model, system=system, messages=kwargs["messages"]).input_tokens
        except Exception:
            pass
        _log_usage(task + " [cut off]", model, usage, False)
        raise OutputTooLong(task) from e

    usage = {"input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens}
    refused = response.stop_reason == "refusal"
    if response.stop_reason == "max_tokens":
        _log_usage(task + " [cut off]", model, usage, False)
        raise OutputTooLong(task)

    saved = {"task": task, "model": model, "served_by": response.model, "prompt_file": prompt_file,
             "refused": refused, "usage": usage,
             "output": None if refused else response.parsed_output.model_dump(mode="json")}
    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(saved, f, indent=1)
    _log_usage(task, model, usage, False)
    if refused:
        return None
    return response.parsed_output

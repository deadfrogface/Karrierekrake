"""Ausgelagert aus cv_llm_runtime.py (Dateigröße); cv_llm_runtime importiert alles wieder, Aufrufer bleiben gleich."""

from __future__ import annotations
import logging
from pathlib import Path
from typing import Any


logger = logging.getLogger("core.cv_llm_runtime")  # Name des Hauptmoduls behalten


CV_MODEL_FILENAME = "Qwen3.5-4B-Q4_K_M.gguf"


CV_MODEL_DIRNAME = "qwen3.5-4b"


CV_MODEL_REL = Path("models") / CV_MODEL_DIRNAME / CV_MODEL_FILENAME


def _linux_physical_cpu_count(root: Path | None = None) -> int | None:
    """Distinct (package, core) ids under sysfs. None when topology is absent."""
    cpu_root = root or Path("/sys/devices/system/cpu")
    if not cpu_root.is_dir():
        return None
    pairs: set[tuple[int, int]] = set()
    for cpu in cpu_root.glob("cpu[0-9]*"):
        core = cpu / "topology" / "core_id"
        package = cpu / "topology" / "physical_package_id"
        try:
            core_id = int(core.read_text(encoding="utf-8").strip())
            package_id = (
                int(package.read_text(encoding="utf-8").strip()) if package.is_file() else 0
            )
        except (OSError, ValueError):
            continue
        pairs.add((package_id, core_id))
    if not pairs:
        return None
    return max(1, len(pairs))


def _fallback_physical_count(logical: int | None) -> int:
    """``max(1, os.cpu_count() // 2)``. ``None`` or ``0`` yields 1."""
    if not logical:
        return 1
    return max(1, int(logical) // 2)


def thread_reserve(physical: int, logical: int) -> int:
    """Cores left free for the GUI and the display server.

    Tester, UI, shared VM with unregulated background load, 8 physical
    cores, no SMT, commit ``3a41462``,
    ``KARRIEREKRAKE_CV_IMPORT_TIMEOUT_S=900``, three alternating runs,
    fresh app start. ``n_threads=8`` (batch 8) took 179.7 s (178.2–179.8)
    and the child used 7.0 cores. ``n_threads=7`` (batch still 8) took
    131.7 s (130.6–133.7). The spans do not overlap, so the direction is
    that 7 threads were faster in that UI. The size of the gap is not an
    expected gain. The controlled comparison is the headless 7/7 vs 8/8
    remeasurement on the 4-core agent VM. llama threads wait on the
    slowest thread, and the GUI plus the display server need about 0.5
    cores. Headless with 8 threads on the tester VM: prompt 1880 tokens
    in 40.5 s (46 tok/s), generation 804 tokens in 110 s (7.3 tok/s).
    GUI CPU over 60 s, bar and no child: app 0.10 cores plus Xvfb 0.28,
    sum 0.38 cores. During the import the app used 0.24 cores.

    Reserve one core only when there is no SMT (logical == physical) and
    at least four physical cores. The SMT branch (reserve 0) is not
    measured. A 2-core/4-thread shape would keep 2/4, on the assumption
    that the GUI and the display server sit on the sibling threads.
    Below four cores and no SMT, one thread less would halve the compute,
    so the reserve stays 0. An 11th-gen i3 may be 2C/4T (i3-1115G4) or
    4C/8T (i3-1125G4). That model is unknown, and neither shape has been
    measured.
    """
    if int(logical) == int(physical) and int(physical) >= 4:
        return 1
    return 0


# Slack so an off-by-one between our token count and llama's internal prompt
# does not clamp the completion. On DE_01 the counter matched usage.prompt_tokens.
CV_LLM_CTX_SLACK_TOKENS = 8


# Complete answers already observed: 655 tokens (DE_01) and 804 (tester CV).
# 832 is above both, so a generation that starts can hold an answer of that
# size. A smaller remainder is llm_prompt_too_long and does not run the model.
CV_LLM_MIN_COMPLETION_TOKENS = 832


# Same document and the same settings fail the same way. No automatic retry.
# The child stores the code only; user copy is the UI PR.
INPUT_CONDITIONED_LLM_ERROR_CODES = frozenset(
    {
        "llm_prompt_too_long",
        "llm_output_truncated",
    }
)


# Wall-clock limit. Depends on the machine, so it is not deterministic and
# not input-conditioned. Still no automatic retry. The UI PR offers a manual
# retry. The child stores the code only.
LLM_TIMEOUT_ERROR_CODE = "llm_timeout"


CODE_ONLY_LLM_ERROR_CODES = INPUT_CONDITIONED_LLM_ERROR_CODES | frozenset(
    {LLM_TIMEOUT_ERROR_CODE}
)


def completion_token_budget(n_ctx: int, n_prompt: int) -> int:
    """``max_tokens = min(cap, n_ctx - prompt tokens - slack)``.

    The cap is 4096, or ``KARRIEREKRAKE_CV_LLM_MAX_TOKENS`` when that
    variable is set. Raises ``llm_prompt_too_long`` when the context
    remainder is below ``CV_LLM_MIN_COMPLETION_TOKENS``. The exception
    text is the code; the numbers go to the log.
    """
    from core.cv_docpick_import import CvImportError, llm_max_tokens_cap

    room = int(n_ctx) - int(n_prompt) - CV_LLM_CTX_SLACK_TOKENS
    if room < CV_LLM_MIN_COMPLETION_TOKENS:
        logger.error(
            "llm_prompt_too_long n_ctx=%s n_prompt=%s slack=%s room=%s minimum=%s",
            n_ctx,
            n_prompt,
            CV_LLM_CTX_SLACK_TOKENS,
            room,
            CV_LLM_MIN_COMPLETION_TOKENS,
        )
        raise CvImportError("llm_prompt_too_long", "llm_prompt_too_long")
    cap, _source = llm_max_tokens_cap()
    if cap < 1:
        raise CvImportError("llm_bad_config", "llm_bad_config")
    return min(int(cap), room)


def _gguf_chat_prompt_token_ids(llm: Any, messages: list[dict[str, Any]]) -> list[int]:
    from llama_cpp import llama_chat_format

    meta = getattr(llm, "metadata", None) or {}
    template = meta.get("tokenizer.chat_template")
    if not isinstance(template, str) or not template:
        from core.cv_docpick_import import CvImportError

        logger.error(
            "llm_prompt_too_long reason=missing_chat_template n_ctx_unknown=1"
        )
        raise CvImportError("llm_prompt_too_long", "llm_prompt_too_long")
    eos_id = int(llm.token_eos())
    bos_id = int(llm.token_bos())
    model = llm._model
    eos = model.token_get_text(eos_id) if eos_id != -1 else ""
    bos = model.token_get_text(bos_id) if bos_id != -1 else ""
    formatter = llama_chat_format.Jinja2ChatFormatter(
        template=template,
        eos_token=eos,
        bos_token=bos,
        stop_token_ids=[eos_id],
    )
    rendered = formatter(messages=messages)
    token_ids = llm.tokenize(
        rendered.prompt.encode("utf-8"),
        add_bos=not rendered.added_special,
        special=True,
    )
    return [int(token) for token in token_ids]


def _gguf_chat_prompt_token_count(llm: Any, messages: list[dict[str, Any]]) -> int:
    return len(_gguf_chat_prompt_token_ids(llm, messages))


def _child_stamp(origin: dict[str, float | None]) -> tuple[float, float]:
    """``(absolute monotonic, delta)``. The delta is not a wall clock."""
    from core.cv_phase_events import phase_clock

    now = phase_clock()
    if origin["t"] is None:
        origin["t"] = now
    return now, now - float(origin["t"])


def _prefix_reuse_from_stderr(blob: str) -> tuple[int, str]:
    """``(reused, remaining)`` from llama.cpp's verbose generate line."""
    import re

    if "full prompt already cached, skipping reset" in blob:
        return 1, "0"
    if "re-evaluating full prompt" in blob:
        return 0, "full"
    match = re.search(r"remaining (\d+) prompt tokens to eval", blob)
    if match is not None:
        remaining = match.group(1)
        return (1 if remaining == "0" else 0), remaining
    return 0, "unknown"


def _sample_private_commit(stage: str) -> None:
    """One private-commit read while weights are still resident. No poll loop."""
    from core.cv_docpick_import import _enforce_peak_rss

    _enforce_peak_rss(stage=stage, include_llama_server=False)


def _interesting_load_line(line: str) -> bool:
    """Buffer-type and CPU-feature lines from llama.cpp. Nothing else."""
    text = line.strip()
    if "model buffer" in text or "compute buffer" in text:
        return True
    return text.startswith("CPU :")


def _construct_llama(llama_cls: Any, **kwargs: Any) -> tuple[Any, str]:
    """Construct Llama. ``verbose`` stays false so llama.cpp does not write fd 2.

    Native llama.cpp writes to file descriptor 2 and bypasses Python logging.
    The import child discards that descriptor. This function does not turn
    the llama logger on.
    """
    import contextlib
    import io

    blob = io.StringIO()
    kwargs["verbose"] = False
    # File-backed weights. A private copy of the GGUF is commit charge the
    # #69 job peak counts. mlock would pin that copy.
    kwargs["use_mmap"] = True
    kwargs["use_mlock"] = False
    with contextlib.redirect_stderr(blob):
        llm = llama_cls(**kwargs)
    return llm, blob.getvalue()


_THINK_OPEN = "<think>"


_THINK_CLOSE = "</think>"


class ThinkTokenCount:
    """Stream chunks inside a think block, including a count of zero.

    One chunk is one token. ``reasoning_content`` counts as a think token.
    Content before ``<think>`` and after ``</think>`` does not. The total
    stays 0 when ``/no_think`` keeps the block out of the stream.
    """

    def __init__(self) -> None:
        self.total = 0
        self._inside = False
        self._tail = ""

    def note(self, content: str | None, reasoning: str | None = None) -> None:
        if reasoning:
            self.total += 1
        if content:
            self._note_content(str(content))

    def _note_content(self, piece: str) -> None:
        buf = self._tail + piece
        counted = False
        while True:
            if not self._inside:
                idx = buf.find(_THINK_OPEN)
                if idx < 0:
                    break
                self._inside = True
                buf = buf[idx + len(_THINK_OPEN) :]
                counted = True
            else:
                idx = buf.find(_THINK_CLOSE)
                if idx < 0:
                    counted = True
                    break
                counted = True
                self._inside = False
                buf = buf[idx + len(_THINK_CLOSE) :]
        if counted:
            self.total += 1
        keep = max(len(_THINK_OPEN), len(_THINK_CLOSE)) - 1
        self._tail = buf[-keep:] if buf else ""


def _tok_per_s(tokens: int, seconds: float) -> float:
    """Tokens per second. ``0`` when either side is not a positive duration."""
    if tokens <= 0 or seconds <= 0:
        return 0.0
    return round(float(tokens) / float(seconds), 3)


def _blank_llm_step() -> dict[str, Any]:
    """Numeric timings plus fixed identifiers. No free text."""
    return {
        "prompt_tokens": 0,
        "prompt_eval_s": 0.0,
        "prompt_tok_per_s": 0.0,
        "gen_tokens": 0,
        "gen_s": 0.0,
        "gen_tok_per_s": 0.0,
        "n_threads": 0,
        "physical_cores": 0,
        "physical_cores_source": "",
        "ggml_cpu_isa": "",
        "ggml_cpu_backend": "",
        "timing_source": "",
        "peak_job_memory_used_bytes": 0,
        "peak_counter": "PeakJobMemoryUsed",
    }


_LLM_STEP_SOURCES = frozenset({"", "psutil", "fallback"})


_LLM_STEP_TIMING = frozenset({"", "llama_perf_context", "phase_clock"})


_llm_totals: dict[str, float] = {"calls": 0, "load_s": 0.0, "prompt_eval_s": 0.0, "gen_s": 0.0}

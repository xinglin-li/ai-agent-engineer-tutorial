"""The experiments stay valid: their code parses, their results are saved, and each keeps the parts its question needs."""

import ast
import hashlib
import json
import re
from pathlib import Path

NOTEBOOKS = sorted(Path("notebooks").glob("*.ipynb"))


def _cells(path: Path) -> list[dict[str, object]]:
    cells: list[dict[str, object]] = json.loads(path.read_text(encoding="utf-8"))["cells"]
    return cells


def _source(cell: dict[str, object]) -> str:
    source = cell["source"]
    return "".join(source) if isinstance(source, list) else str(source)


def test_there_is_a_first_conversation_notebook() -> None:
    assert Path("notebooks/01_first_conversation.ipynb") in NOTEBOOKS


def test_notebook_code_cells_parse() -> None:
    for path in NOTEBOOKS:
        for i, cell in enumerate(_cells(path)):
            if cell["cell_type"] != "code":
                continue
            code = "\n".join(line for line in _source(cell).splitlines() if not line.lstrip().startswith(("!", "%")))
            ast.parse(code, filename=f"{path.name} cell {i}")


def test_first_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/01_first_conversation.ipynb")))
    for needle in ["enable_tracing", "interrupt", "confirm(", "span_tree", "vllm serve", "tool-call-parser"]:
        assert needle in text, needle


def test_an_experiment_is_saved_with_the_results_of_our_run_or_says_that_there_are_none() -> None:
    for path in NOTEBOOKS:
        cells = _cells(path)
        outputs = [o for c in cells if c["cell_type"] == "code" for o in c["outputs"]]  # type: ignore[attr-defined]
        if "Our run is not finished yet" in _source(cells[0]):
            assert outputs == [], path.name
            continue
        assert "from our own run" in _source(cells[0]), path.name
        assert outputs, path.name
        assert not [o for o in outputs if o["output_type"] == "error"], path.name


def test_the_results_name_nobody_and_no_folder_of_our_computers() -> None:
    private = re.compile(
        r"[A-Z]:\\\\|/Users/\w|/home/\w|\b[\w.+-]+@(?!v?\d)[\w-]+\.(?:com|org|net)\b|\bhf_[A-Za-z0-9]{20,}|\bsk-[A-Za-z0-9]{20,}"
    )
    for path in NOTEBOOKS:
        found = private.findall(path.read_text(encoding="utf-8"))
        assert found == [], path.name


def test_the_fingerprint_in_a_recipe_is_the_one_of_the_notebook() -> None:
    """A recipe names the notebook that made a model by a hash of all its other cells. Whoever edits a cell renews it."""
    checked = 0
    for path in NOTEBOOKS:
        cells = _cells(path)
        own = [c for c in cells if '"cells_sha256": "' in _source(c)]
        if own:
            checked += 1
            digest = hashlib.sha256("\n\0".join(_source(c) for c in cells if c is not own[0]).encode()).hexdigest()
            assert digest in _source(own[0]), path.name
    assert checked >= 15


def test_everybody_can_start_an_experiment() -> None:
    """The first cells fetch the public repository. They must not need a private Drive folder."""
    for path in NOTEBOOKS:
        code = "\n".join(_source(c) for c in _cells(path) if c["cell_type"] == "code")
        assert '"git", "clone"' in code, path.name
        assert "drive.mount" not in code, path.name


def test_second_notebook_covers_the_lesson() -> None:
    path = Path("notebooks/02_a_day_of_traffic.ipynb")
    assert path in NOTEBOOKS
    text = "\n".join(_source(c) for c in _cells(path))
    for needle in [
        "make_population",
        "run_day",
        "confusion",
        "observed_success",
        "true_success",
        "rewrite_with_llm",
        "RuleAgentModel",
    ]:
        assert needle in text, needle


def test_third_notebook_covers_the_lesson() -> None:
    path = Path("notebooks/03_knowledge_base.ipynb")
    assert path in NOTEBOOKS
    text = "\n".join(_source(c) for c in _cells(path))
    for needle in ["load_questions", "coverage_rows", "CHUNKERS", "BM25Index", "filter_mode", "tenant_notes"]:
        assert needle in text, needle


def test_fourth_notebook_covers_the_lesson() -> None:
    path = Path("notebooks/04_retrieval.ipynb")
    assert path in NOTEBOOKS
    text = "\n".join(_source(c) for c in _cells(path))
    for needle in [
        "BM25Index",
        "DenseIndex",
        "rrf(",
        "CrossEncoderScorer",
        "paired(",
        "MultipleNegativesRankingLoss",
        "0.236",
    ]:
        assert needle in text, needle


def test_fifth_notebook_covers_the_lesson() -> None:
    path = Path("notebooks/05_vector_indexes.ipynb")
    assert path in NOTEBOOKS
    text = "\n".join(_source(c) for c in _cells(path))
    for needle in [
        "faiss_hnsw",
        "faiss_ivfpq",
        "usearch_hnsw",
        "ann_recall",
        "filtered_search",
        "partition",
        "efSearch",
    ]:
        assert needle in text, needle


def test_sixth_notebook_covers_the_lesson() -> None:
    path = Path("notebooks/06_research_baseline.ipynb")
    assert path in NOTEBOOKS
    text = "\n".join(_source(c) for c in _cells(path))
    for needle in [
        "build_research_graph",
        "run_tasks",
        "decontaminate",
        "judge_agreement",
        "numeric_match",
        "paired(",
        "gemma-4-31B",
        "Muse-Glimmer",
        "read_only=True",
    ]:
        assert needle in text, needle


def test_seventh_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/07_teacher_data.ipynb")))
    for needle in [
        "06-heldout-nemotron-ids.json",
        "decontaminate",
        "select_sft",
        "sft_example",
        "07-sft.jsonl",
        "07-retrieval-pairs.jsonl",
        "07-student-runs.jsonl",
        "numeric_match",
        "reasoning_effort",
        "07-router-messages.jsonl",
        "07-injection-texts.jsonl",
        "keep_answered",
    ]:
        assert needle in text, needle


def test_tenth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/10_student_sft.ipynb")))
    for needle in [
        "07-sft.jsonl",
        "LoraConfig",
        "logits_to_keep",
        "SparseLogitsTrainer",
        "merge_and_unload",
        "06-qwen3.5-4b.jsonl",
        "paired(",
        "share of teacher gap closed",
        'save_strategy="steps"',
        'CopyCheckpoints(f"10-checkpoint-{DATA_VERSION}")',
        "with_answer_keys",
        "07-sft-v2.jsonl",
        "resume_from_checkpoint",
        "set_seed(0)",
    ]:
        assert needle in text, needle


def test_eighth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/08_classifiers.ipynb")))
    for needle in [
        "OPENAI_MODELS",
        "ragtruth_rows",
        "lettucedect-ultrabert-380m",
        "07-injection-texts.jsonl",
        "attack_texts",
        "HELD_STYLES",
        "threshold_at_fpr",
        "Galvanize-3",
        "07-router-messages.jsonl",
        "keyword_route",
        "08-results.json",
    ]:
        assert needle in text, needle


def test_ninth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/09_retrieval_finetune.ipynb")))
    for needle in [
        "07-retrieval-pairs.jsonl",
        "mine_hard_negatives",
        "Yuanbao-Reranker-4B",
        "CachedMultipleNegativesRankingLoss",
        "MarginMSELoss",
        "UltraBERT-150M",
        "paired(",
        "09-results.json",
    ]:
        assert needle in text, needle


def test_eleventh_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/11_judges.ipynb")))
    for needle in [
        "granite-guardian-4.1-8b",
        "GUARDIAN_JUDGE_NOTHINK",
        "documents=",
        "Kreflux-AI/Kreflux-Reward-9B",
        "judge_agreement",
        "wrong_is_longer",
        "14-judge-verdicts.jsonl",
        "11-judge-scores.jsonl",
    ]:
        assert needle in text, needle


def test_thirteenth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/13_student_grpo.ipynb")))
    for needle in [
        "GRPOTrainer",
        "signal_tasks",
        "environment_factory",
        'save_strategy="steps"',
        'CopyCheckpoints("13-checkpoint")',
        "with_answer_keys",
        "resume_from_checkpoint",
        "13-results.json",
    ]:
        assert needle in text, needle


def test_fourteenth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/14_answer_keys.ipynb")))
    for needle in [
        "extract_key",
        "REFERENCE_PROMPT",
        "14-answer-keys.jsonl",
        "14-judge-verdicts.jsonl",
        "07-sft-v2.jsonl",
        "judge_agreement",
        "pool.key.where(pool.has_key, pool.old)",
    ]:
        assert needle in text, needle


def test_notebooks_that_import_bm25s_keep_jax_off_the_gpu() -> None:
    """bm25s starts JAX when it is imported, and on Colab JAX then reserves 75% of the GPU. The package sets
    JAX_PLATFORMS, which is too late for a notebook that imports bm25s before the package."""
    for path in NOTEBOOKS:
        code = "\n".join(_source(c) for c in _cells(path) if c["cell_type"] == "code")
        if "import bm25s" in code:
            assert '"JAX_PLATFORMS", "cpu"' in code[: code.index("import bm25s")], path.name


def test_fifteenth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/15_student_quantized.ipynb")))
    for needle in [
        "FP8_DYNAMIC",
        "W4A16",
        "AWQModifier",
        "GPTQModifier",
        "BitsAndBytesConfig",
        '"bf16-again"',
        "07-train-ids.json",
        "paired(",
        "15-results.json",
        'CopyCheckpoints("15-checkpoint")',
    ]:
        assert needle in text, needle


def test_sixteenth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/16_rag_config_search.ipynb")))
    for needle in [
        "TPESampler",
        "RandomSampler",
        "def front(points)",
        "average drop over 500 halvings",
        "Yuanbao-Reranker-4B",
        "REFERENCE_PROMPT",
        "paired(",
        "16-results.json",
    ]:
        assert needle in text, needle


def test_seventeenth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/17_memory.ipynb")))
    for needle in [
        "MEM0_TELEMETRY",
        "GRAPHITI_TELEMETRY_ENABLED",
        "RelateDriver",
        "remove_episode",
        "mem0.delete",
        "make_cases",
        "MemoryStore",
        "17-results.json",
    ]:
        assert needle in text, needle


def test_eighteenth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/18_trimmed_context.ipynb")))
    for needle in [
        "trim_tool_results",
        '"last3-keep300": (3, 300)',
        "vllm:prefix_cache_hits_total",
        "billed as",
        "15-bf16.jsonl",
        "paired(",
        "18-results.json",
    ]:
        assert needle in text, needle


def test_nineteenth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/19_judge_swap.ipynb")))
    for needle in [
        "15-judge-heldout.jsonl",
        "12B again",
        "SHORT_PROMPT",
        "judge_agreement",
        "with_answer_keys",
        "19-results.json",
    ]:
        assert needle in text, needle


def test_twentieth_notebook_covers_the_lesson() -> None:
    text = "\n".join(_source(c) for c in _cells(Path("notebooks/20_student_in_product.ipynb")))
    for needle in [
        "Gateway(",
        "with_backup(",
        '"hermes"',
        "asks_for_clarification",
        "student-w4a16",
        "paired(",
        "20-results.json",
    ]:
        assert needle in text, needle


def test_no_result_brings_scripts_along() -> None:
    """Colab adds buttons and scripts to its tables. On our pages they do nothing but complain."""
    for path in NOTEBOOKS:
        for cell in json.loads(path.read_text(encoding="utf-8"))["cells"]:
            for output in cell.get("outputs", []):
                shown = "".join(output.get("data", {}).get("text/html", []))
                assert "<script" not in shown and "colab-df" not in shown, path.name

from types import SimpleNamespace

from app.evaluation import eval as evaluation

KEYWORDS = [kw for item in evaluation.EVALUATION_DATASET for kw in item["expected_keywords"]]


class FakeLLM:
    def __init__(self, answer=None, error=None):
        self.answer = answer
        self.error = error

    def generate_stream(self, system_prompt, user_prompt, contexts):
        if self.error:
            raise self.error
        return iter([self.answer])


def use(monkeypatch, llm, retrieved_text):
    chunks = [{"chunk": SimpleNamespace(text=retrieved_text)}] if retrieved_text else []
    monkeypatch.setattr(evaluation, "get_llm_provider", lambda: llm)
    monkeypatch.setattr(evaluation, "hybrid_retrieval", lambda *a, **k: chunks)


def test_report_shape_and_perfect_scores(monkeypatch):
    everything = " ".join(KEYWORDS)
    use(monkeypatch, FakeLLM(f"{everything} [1]"), everything)

    report = evaluation.evaluate_rag_pipeline(None, 1)

    assert report["status"] == "success"
    assert report["eval_queries_run"] == len(evaluation.EVALUATION_DATASET)
    assert report["metrics"] == {
        "faithfulness": 95.0,
        "answer_relevance": 100.0,
        "context_recall": 100.0,
        "citation_accuracy": 100.0,
    }
    assert report["performance"]["average_tokens"] > 0


def test_answer_without_a_citation_marker_scores_zero_citation_accuracy(monkeypatch):
    everything = " ".join(KEYWORDS)
    use(monkeypatch, FakeLLM(everything), everything)

    report = evaluation.evaluate_rag_pipeline(None, 1)

    assert report["metrics"]["citation_accuracy"] == 0.0


def test_no_context_and_an_honest_refusal_is_faithful(monkeypatch):
    use(monkeypatch, FakeLLM("Sorry, that is not available in your documents."), "")

    report = evaluation.evaluate_rag_pipeline(None, 1)

    assert report["metrics"]["context_recall"] == 0.0
    assert report["metrics"]["faithfulness"] == 100.0
    # nothing was retrieved, so there was nothing to cite
    assert report["metrics"]["citation_accuracy"] == 100.0


def test_llm_failure_is_reported_as_an_error_answer_not_raised(monkeypatch):
    use(monkeypatch, FakeLLM(error=RuntimeError("provider down")), "")

    report = evaluation.evaluate_rag_pipeline(None, 1)

    assert report["status"] == "success"
    assert report["metrics"]["answer_relevance"] == 0.0
    assert report["metrics"]["faithfulness"] == 90.0

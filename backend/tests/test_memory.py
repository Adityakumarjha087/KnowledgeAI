from app.core.config import settings
from app.services import memory


HISTORY = [
    {"role": "user", "content": "What is the leave policy?"},
    {"role": "assistant", "content": "Employees get 20 days."},
]


class FakeLLM:
    def __init__(self, tokens=None, error=None):
        self.tokens = tokens or []
        self.error = error
        self.calls = []

    def generate_stream(self, system_prompt, user_prompt, contexts):
        self.calls.append(user_prompt)
        if self.error:
            raise self.error
        return iter(self.tokens)


def use_llm(monkeypatch, llm, api_key="sk-real-key"):
    monkeypatch.setattr(settings, "LLM_API_KEY", api_key)
    monkeypatch.setattr(memory, "get_llm_provider", lambda: llm)


def test_format_history_labels_roles():
    text = memory.format_history_for_rewrite(HISTORY)
    assert text == "User: What is the leave policy?\nAssistant: Employees get 20 days."


def test_empty_history_returns_original(monkeypatch):
    llm = FakeLLM(["unused"])
    use_llm(monkeypatch, llm)
    assert memory.rewrite_query("and sick leave?", []) == "and sick leave?"
    assert llm.calls == []


def test_placeholder_api_key_skips_rewrite(monkeypatch):
    llm = FakeLLM(["unused"])
    use_llm(monkeypatch, llm, api_key="your_api_key_here")
    assert memory.rewrite_query("and sick leave?", HISTORY) == "and sick leave?"
    assert llm.calls == []


def test_rewrite_strips_quotes_and_uses_history(monkeypatch):
    llm = FakeLLM(['"Sick leave ', 'policy"'])
    use_llm(monkeypatch, llm)
    assert memory.rewrite_query("and sick leave?", HISTORY) == "Sick leave policy"
    assert "Employees get 20 days." in llm.calls[0]


def test_only_last_four_messages_are_sent(monkeypatch):
    llm = FakeLLM(["standalone"])
    use_llm(monkeypatch, llm)
    long_history = [{"role": "user", "content": f"message {i}"} for i in range(6)]
    memory.rewrite_query("next?", long_history)
    assert "message 1" not in llm.calls[0]
    assert "message 2" in llm.calls[0]


def test_unusable_rewrites_fall_back_to_original(monkeypatch):
    for tokens in ([""], ["I could not rewrite this"], ["x" * 250]):
        use_llm(monkeypatch, FakeLLM(tokens))
        assert memory.rewrite_query("and sick leave?", HISTORY) == "and sick leave?"


def test_llm_failure_falls_back_to_original(monkeypatch):
    use_llm(monkeypatch, FakeLLM(error=RuntimeError("boom")))
    assert memory.rewrite_query("and sick leave?", HISTORY) == "and sick leave?"

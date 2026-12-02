from app.models.chunk import DocumentChunk
from app.models.document import Document
from app.models.user import User
from app.rag import retrieval
from app.rag.retrieval import get_lexical_search, get_semantic_search, hybrid_retrieval


def make_user(db, email):
    user = User(email=email, hashed_password="pwd")
    db.add(user)
    db.commit()
    return user


def make_doc(db, user, filename, chunks):
    """chunks: list of (text, embedding) pairs."""
    doc = Document(user_id=user.id, filename=filename, file_type="txt", file_size=1)
    db.add(doc)
    db.commit()
    for i, (text, embedding) in enumerate(chunks):
        db.add(DocumentChunk(document_id=doc.id, user_id=user.id, chunk_index=i, text=text, embedding=embedding))
    db.commit()
    return doc


def test_lexical_search_matches_any_term_case_insensitively(db_session):
    user = make_user(db_session, "lex1@rag.com")
    make_doc(db_session, user, "a.txt", [
        ("Annual LEAVE policy", [1.0, 0.0]),
        ("Expense reimbursement rules", [0.0, 1.0]),
    ])
    found = get_lexical_search(db_session, "leave", user.id)
    assert [c.text for c in found] == ["Annual LEAVE policy"]


def test_lexical_search_ignores_short_terms_but_keeps_a_short_query(db_session):
    user = make_user(db_session, "lex2@rag.com")
    make_doc(db_session, user, "a.txt", [("Notes on VPN access", [1.0]), ("Something else", [1.0])])
    # "on" is too short to be a search term, so only "VPN" is matched
    assert len(get_lexical_search(db_session, "on VPN", user.id)) == 1
    # a query made only of short words falls back to the raw query
    assert len(get_lexical_search(db_session, "VP", user.id)) == 1


def test_lexical_search_can_be_scoped_to_one_document(db_session):
    user = make_user(db_session, "lex3@rag.com")
    doc_a = make_doc(db_session, user, "a.txt", [("travel policy for staff", [1.0])])
    make_doc(db_session, user, "b.txt", [("travel budget limits", [1.0])])
    assert len(get_lexical_search(db_session, "travel", user.id)) == 2
    scoped = get_lexical_search(db_session, "travel", user.id, document_id=doc_a.id)
    assert [c.document_id for c in scoped] == [doc_a.id]


def test_semantic_search_ranks_by_cosine_similarity(db_session):
    user = make_user(db_session, "sem1@rag.com")
    make_doc(db_session, user, "a.txt", [
        ("far", [0.0, 1.0]),
        ("near", [1.0, 0.1]),
        ("exact", [2.0, 0.0]),
    ])
    ranked = get_semantic_search(db_session, [1.0, 0.0], user.id)
    assert [c.text for c, _ in ranked][0] == "exact"
    assert [c.text for c, _ in ranked] == ["exact", "near", "far"]
    assert ranked[0][1] == 1.0


def test_semantic_search_skips_chunks_without_embeddings_and_honours_limit(db_session):
    user = make_user(db_session, "sem2@rag.com")
    make_doc(db_session, user, "a.txt", [
        ("no vector", None),
        ("one", [1.0, 0.0]),
        ("two", [0.5, 0.5]),
    ])
    ranked = get_semantic_search(db_session, [1.0, 0.0], user.id, limit=1)
    assert [c.text for c, _ in ranked] == ["one"]


def test_semantic_search_with_a_zero_vector_scores_zero(db_session):
    user = make_user(db_session, "sem3@rag.com")
    make_doc(db_session, user, "a.txt", [("one", [1.0, 0.0])])
    ranked = get_semantic_search(db_session, [0.0, 0.0], user.id)
    assert ranked[0][1] == 0.0


def test_hybrid_retrieval_scopes_to_a_document_and_cites_its_filename(db_session, monkeypatch):
    class FixedEmbeddings:
        def get_embedding(self, text):
            return [1.0, 0.0]

    monkeypatch.setattr(retrieval, "get_embedding_provider", lambda: FixedEmbeddings())
    user = make_user(db_session, "hyb1@rag.com")
    doc_a = make_doc(db_session, user, "handbook.txt", [("remote work policy", [1.0, 0.0])])
    make_doc(db_session, user, "other.txt", [("remote access tokens", [1.0, 0.0])])

    results = hybrid_retrieval(db_session, "remote", user.id, document_id=doc_a.id)
    assert [r["filename"] for r in results] == ["handbook.txt"]
    assert results[0]["similarity"] == 1.0
    assert results[0]["rrf_score"] > 0


def test_hybrid_retrieval_respects_the_result_limit(db_session, monkeypatch):
    class FixedEmbeddings:
        def get_embedding(self, text):
            return [1.0, 0.0]

    monkeypatch.setattr(retrieval, "get_embedding_provider", lambda: FixedEmbeddings())
    user = make_user(db_session, "hyb2@rag.com")
    make_doc(db_session, user, "a.txt", [(f"security note {i}", [1.0, 0.0]) for i in range(4)])
    assert len(hybrid_retrieval(db_session, "security", user.id, limit=2)) == 2

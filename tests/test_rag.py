from app.rag import split_text


def test_split_text_returns_chunks():
    text = (
        "Remote work is allowed for two days each week. "
        "Employees need manager approval before changing their schedule. "
        "Team meetings on Monday remain mandatory."
    )

    chunks = split_text(text, chunk_size=60, chunk_overlap=10)

    assert len(chunks) >= 2
    assert all(chunk.strip() for chunk in chunks)

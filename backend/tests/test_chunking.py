from paperpilot.chunking import chunk_page


def test_short_page_is_one_chunk_and_blank_page_none():
    assert chunk_page("A process is a program.\nIt has a state.") == ["A process is a program.\nIt has a state."]
    assert chunk_page("  \n ") == []


def test_long_page_splits_at_line_ends_within_size():
    lines = [f"Sentence number {i} about scheduling." for i in range(100)]
    chunks = chunk_page("\n".join(lines), size=200)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)
    assert all(any(line in c for c in chunks) for line in lines)


def test_one_giant_line_is_split():
    chunks = chunk_page("word " * 1000, size=300)
    assert all(len(c) <= 300 for c in chunks) and len(chunks) > 10

def chunk_page(text: str, size: int = 900) -> list[str]:
    """Split one page at line ends. A chunk never spans pages, so its citation is exact."""
    chunks, current = [], ""
    for line in filter(None, (" ".join(raw.split()) for raw in text.splitlines())):
        while len(line) > size:
            cut = line.rfind(" ", 0, size)
            cut = cut if cut > 0 else size
            line, head = line[cut:].strip(), line[:cut]
            chunks += [current, head] if current else [head]
            current = ""
        if current and len(current) + len(line) + 1 > size:
            chunks.append(current)
            current = ""
        current = f"{current}\n{line}" if current else line
    return chunks + [current] if current else chunks

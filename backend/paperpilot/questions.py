"""Regex splitting of an exam paper into questions. What it cannot read is flagged, never guessed."""
import re

SECTION = re.compile(r"^(?:PART|SECTION)\s*[-–—:]?\s*([A-Z]|[IVX]+)\b", re.I)
EACH = re.compile(r"\d+\s*[x×X*]\s*(\d+)\s*=\s*\d+")
OR = re.compile(r"^\(?\s*OR\s*\)?$", re.I)
START = re.compile(r"^(?:Q\.?\s*)?(\d{1,2})\s*[.)](?!\d)\s*(?:\(?\s*([a-hA-H])\s*\))?\s*(.*)$")
PART = re.compile(r"^\(?\s*([abAB])\s*\)\s*(.*)$")
# Only at the end of a line, so "f(2) = 1" mid-sentence is left alone.
MARKS = re.compile(r"[\(\[]\s*(\d{1,2}(?:\s*\+\s*\d{1,2})*)\s*(?:marks?)?\s*[\)\]]\s*$", re.I)


def extract(pages: list[str]) -> tuple[list[dict], list[int]]:
    questions: list[dict] = []
    current = section = each = None
    last, or_pending, seen_section = 0, False, False
    productive: set[int] = set()

    def add_line(q, text):
        if m := MARKS.search(text):
            q["found"].append(sum(int(n) for n in m[1].split("+")))
            text = text[:m.start()]
        if text.strip():
            q["lines"].append(text.strip())

    for page, content in enumerate(pages, 1):
        for line in filter(None, (l.strip() for l in content.splitlines())):
            if m := SECTION.match(line):
                if not seen_section:
                    # Numbered lines without marks above the first section are an instruction list.
                    questions, seen_section = [q for q in questions if q["found"]], True
                    productive = {q["page"] for q in questions}
                section, current, last, or_pending = m[1].upper(), None, 0, False
                each = int(e[1]) if (e := EACH.search(line)) else None
                continue
            if current is None and (e := EACH.search(line)):
                each = int(e[1])
                continue
            if OR.match(line):
                or_pending, current = True, None
                continue

            start, part = START.match(line), PART.match(line)
            number = letter = body = None
            if start:
                n, l = int(start[1]), (start[2] or "").lower()
                if n > last or (n == last and l and (not questions or l != questions[-1]["part"])):
                    number, letter, body = n, l, start[3]
            elif part and last and (or_pending or (questions and questions[-1]["part"])):
                number, letter, body = last, part[1].lower(), part[2]

            if number is None:
                if current:
                    add_line(current, line)
                    if MARKS.search(line):
                        productive.add(page)
                continue

            current = {"number": number, "part": letter, "section": section, "page": page, "each": each,
                       "lines": [], "found": [], "group": None}
            if or_pending and questions:
                group = questions[-1]["group"] or f"{section or ''}{questions[-1]['number']}"
                questions[-1]["group"] = current["group"] = group
            or_pending, last = False, number
            add_line(current, body)
            questions.append(current)
            productive.add(page)

    out = [{"label": f"{q['number']}({q['part']})" if q["part"] else str(q["number"]),
            "section": f"Part {q['section']}" if q["section"] else None,
            "marks": sum(q["found"]) or q["each"], "page": q["page"], "choice_group": q["group"],
            "text": " ".join(q["lines"])} for q in questions if q["lines"]]
    flagged = {n for n, content in enumerate(pages, 1) if content.strip() and n not in productive}
    flagged |= {q["page"] for q in out if q["marks"] is None}
    return out, sorted(flagged)

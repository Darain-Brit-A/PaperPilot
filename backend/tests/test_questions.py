from paperpilot.questions import extract

PAPER = """OPERATING SYSTEMS
Answer all questions
PART A (2 x 2 = 4 marks)
1. Define a process. (2)
2.What is paging?
PART B (2 x 13 = 26 marks)
3. (a) Explain scheduling
with an example. (13)
OR
(b) Explain semaphores. [13 marks]
4. a) Explain (i) FIFO (ii) LRU. (7+6)
(OR)
4. b) Explain deadlock. (13)"""


def test_labels_marks_sections_and_choice_groups():
    questions, unparsed = extract([PAPER])
    assert [(q["label"], q["marks"], q["section"], q["choice_group"]) for q in questions] == [
        ("1", 2, "Part A", None), ("2", 2, "Part A", None),
        ("3(a)", 13, "Part B", "B3"), ("3(b)", 13, "Part B", "B3"),
        ("4(a)", 13, "Part B", "B4"), ("4(b)", 13, "Part B", "B4")]
    assert questions[2]["text"] == "Explain scheduling with an example."
    assert unparsed == []


def test_page_numbers_and_unparsed_pages_are_flagged_not_guessed():
    questions, unparsed = extract(["Instructions to candidates only.", "1. Define a thread. (2)", "~~ smudge ~~",
                                   "", "Section C\n2. No marks anywhere here."])
    assert [(q["label"], q["page"], q["marks"]) for q in questions] == [("1", 2, 2), ("2", 5, None)]
    assert unparsed == [1, 3, 5]


def test_numbers_inside_a_question_do_not_start_a_new_one():
    questions, _ = extract(["5. Compare these: (5)\n1. first fit\n2. best fit\n6. Next one. (5)"])
    assert [q["label"] for q in questions] == ["5", "6"]
    assert "best fit" in questions[0]["text"]

"""Regenerate the synthetic sample PDFs: cd backend && uv run python ../samples/generate.py
All content is invented; it is not any university's real material."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

HERE = Path(__file__).parent

NOTES = [
    ("Unit 1: Processes", [
        "An operating system is a program that manages computer hardware and acts as an intermediary between the user and the machine.",
        "A process is a program in execution. A process moves between the new, ready, running, waiting and terminated states.",
        "The process control block stores the process state, program counter, CPU registers, scheduling information and memory limits.",
        "A context switch saves the state of the old process and loads the saved state of the new process. It is pure overhead.",
        "A thread is a basic unit of CPU utilisation. Threads of one process share code, data and open files but have their own stack and registers.",
    ]),
    ("Unit 2: CPU Scheduling", [
        "First come first served scheduling runs processes in arrival order and suffers from the convoy effect.",
        "Shortest job first gives the minimum average waiting time but needs the length of the next CPU burst in advance.",
        "Round robin scheduling gives each process a small time quantum and then moves it to the tail of the ready queue.",
        "Priority scheduling can starve low priority processes. Aging solves starvation by slowly raising the priority of waiting processes.",
    ]),
    ("Unit 3: Synchronisation and Deadlocks", [
        "A race condition occurs when the outcome depends on the order in which processes access shared data.",
        "A semaphore is an integer variable accessed only through the atomic operations wait and signal.",
        "A solution to the critical section problem must satisfy mutual exclusion, progress and bounded waiting.",
        "A deadlock can arise only if four conditions hold simultaneously: mutual exclusion, hold and wait, no preemption, and circular wait.",
        "The banker's algorithm avoids deadlock by granting a request only if the resulting state is safe.",
    ]),
    ("Unit 4: Memory Management", [
        "Paging divides logical memory into pages and physical memory into frames of the same size. It removes external fragmentation.",
        "The translation lookaside buffer is a small fast cache of recent page table entries.",
        "A page fault occurs when a process accesses a page that is not in physical memory.",
        "Belady's anomaly means that the FIFO page replacement algorithm can produce more page faults when given more frames.",
        "Thrashing happens when a process spends more time paging than executing.",
    ]),
    ("Unit 5: File Systems", [
        "A file is a named collection of related information recorded on secondary storage.",
        "Contiguous allocation gives fast direct access but causes external fragmentation.",
        "Linked allocation has no external fragmentation but does not support efficient direct access.",
        "Indexed allocation keeps all block pointers of a file together in an index block.",
    ]),
]


def paper(part_a, part_b, part_c):
    lines = ["OPERATING SYSTEMS - MODEL EXAMINATION", "PART A (5 x 2 = 10 marks)"]
    lines += [f"{i}. {q} (2)" for i, q in enumerate(part_a, 1)]
    lines.append("PART B (2 x 13 = 26 marks)")
    for n, (a, b) in enumerate(part_b, 6):
        lines += [f"{n}. (a) {a} (13)", "OR", f"(b) {b} (13)"]
    lines.append("PART C (1 x 15 = 15 marks)")
    a, b = part_c
    lines += [f"8. (a) {a} (15)", "OR", f"(b) {b} (15)"]
    return lines


PAPERS = {
    "os-paper-2022.pdf": paper(
        ["Define a process.", "What is a context switch?", "State the four necessary conditions for deadlock.",
         "What is a page fault?", "What is a file?"],
        [("Explain round robin and shortest job first scheduling with an example.",
          "Explain the process state diagram and the process control block."),
         ("Explain deadlock avoidance using the banker's algorithm.",
          "Explain paging with a translation lookaside buffer.")],
        ("Compare the FIFO, LRU and optimal page replacement algorithms.",
         "Discuss contiguous, linked and indexed file allocation methods."),
    ),
    "os-paper-2023.pdf": paper(
        ["What is a thread?", "Define a semaphore.", "What is thrashing?",
         "What is a race condition?", "List the necessary conditions for a deadlock."],
        [("Describe the first come first served and priority scheduling algorithms.",
          "Explain the critical section problem and its solution using semaphores."),
         ("Explain how the banker's algorithm is used to avoid deadlock.",
          "Describe paging hardware and the role of the translation lookaside buffer.")],
        ("Explain page replacement algorithms with suitable examples.",
         "Explain the dining philosophers problem and a deadlock free solution."),
    ),
    "os-paper-2024-scanned.pdf": paper(
        ["What is an operating system?", "Define a process.", "What is Belady's anomaly?",
         "What is starvation?", "Define a page fault."],
        [("Explain CPU scheduling algorithms: shortest job first and round robin.",
          "Explain the contents of a process control block."),
         ("Explain deadlock prevention techniques in detail.",
          "Explain the file allocation methods used by file systems.")],
        ("Explain the banker's algorithm for deadlock avoidance with an example.",
         "Explain demand paging and page replacement in detail."),
    ),
}


def text_pdf(path, pages):
    pdf = canvas.Canvas(str(path), pagesize=A4, invariant=1)
    for heading, lines in pages:
        y = 790
        pdf.setFont("Helvetica-Bold", 14)
        pdf.drawString(60, y, heading)
        y -= 34
        pdf.setFont("Helvetica", 11)
        for line in lines:
            for part in simpleSplit(line, "Helvetica", 11, 475):
                pdf.drawString(60, y, part)
                y -= 16
            y -= 10
        pdf.showPage()
    pdf.save()


def scan_pdf(path, lines):
    """Image only, no text layer: forces OCR."""
    page = Image.new("L", (1654, 2339), 250)
    draw = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=32)
    y = 120
    for line in lines:
        words, current = line.split(), ""
        for word in words:
            if draw.textlength(f"{current} {word}", font=font) > 1400:
                draw.text((120, y), current.strip(), font=font, fill=20)
                y += 46
                current = ""
            current += f" {word}"
        draw.text((120, y), current.strip(), font=font, fill=20)
        y += 70
    page.rotate(0.3, fillcolor=250).save(path, resolution=200)


if __name__ == "__main__":
    text_pdf(HERE / "os-notes.pdf", NOTES)
    for name, lines in PAPERS.items():
        if "scanned" in name:
            scan_pdf(HERE / name, lines)
        else:
            text_pdf(HERE / name, [(lines[0], lines[1:])])

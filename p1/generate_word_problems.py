#!/usr/bin/env python3
"""Generate monochrome A4 PDF word-problem worksheets for Primary 1 (P1) students.

Uses only the Python standard library (zero external dependencies).
Generates 3 questions on 1 A4 page by default — 1 from each of 3 P1 word-problem
patterns — with large kid-friendly typography, generous working space, no color,
no answer key, and no duplicate questions on the same page.
"""

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

# A4 dimensions in PDF points (210 mm x 297 mm)
A4_WIDTH = 595.28
A4_HEIGHT = 841.89

# Standard Helvetica character widths (in 1/1000 em) for accurate word wrapping
HELVETICA_WIDTHS: dict[str, int] = {
    " ": 278, "!": 278, '"': 355, "#": 556, "$": 556, "%": 889, "&": 667, "'": 191,
    "(": 333, ")": 333, "*": 389, "+": 584, ",": 278, "-": 333, ".": 278, "/": 278,
    "0": 556, "1": 556, "2": 556, "3": 556, "4": 556, "5": 556, "6": 556, "7": 556,
    "8": 556, "9": 556, ":": 278, ";": 278, "<": 584, "=": 584, ">": 584, "?": 556,
    "@": 1015,
    "A": 667, "B": 667, "C": 722, "D": 722, "E": 667, "F": 611, "G": 778, "H": 722,
    "I": 278, "J": 500, "K": 667, "L": 556, "M": 833, "N": 722, "O": 778, "P": 667,
    "Q": 778, "R": 722, "S": 667, "T": 611, "U": 722, "V": 667, "W": 944, "X": 667,
    "Y": 667, "Z": 611,
    "[": 278, "\\": 278, "]": 278, "^": 469, "_": 556, "`": 333,
    "a": 556, "b": 556, "c": 500, "d": 556, "e": 556, "f": 278, "g": 556, "h": 556,
    "i": 222, "j": 222, "k": 500, "l": 222, "m": 833, "n": 556, "o": 556, "p": 556,
    "q": 556, "r": 333, "s": 500, "t": 278, "u": 556, "v": 500, "w": 722, "x": 500,
    "y": 500, "z": 500,
    "\u2013": 556, "\u2014": 1000,
}


@dataclass(frozen=True)
class WordProblem:
    pattern: int  # 1, 2, or 3
    text: str
    unit: str  # Unit label printed after the answer blank (e.g. "kg", "pencils")
    answer: int


def measure_text(text: str, font_size: float, bold: bool = False) -> float:
    scale = 1.05 if bold else 1.0
    total = sum(HELVETICA_WIDTHS.get(ch, 556) for ch in text)
    return total * font_size * scale / 1000.0


def wrap_text(text: str, max_width: float, font_size: float, bold: bool = False) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if measure_text(candidate, font_size, bold=bold) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


# ---------------------------------------------------------------------------
# Pattern 1: "Same as" (a + b + b  or  a + b + a)
# ---------------------------------------------------------------------------

def _pick_same_as_numbers(max_value: int, rng: random.Random) -> tuple[int, int, bool]:
    """Return (a, b, same_as_second) such that total <= max_value and a != b, a >= 2, b >= 2."""
    candidates: list[tuple[int, int, bool]] = []
    for a in range(2, max_value):
        for b in range(2, max_value):
            if a == b:
                continue
            if a + 2 * b <= max_value:
                candidates.append((a, b, True))
            if 2 * a + b <= max_value:
                candidates.append((a, b, False))
    if not candidates:
        raise ValueError(f"max_value={max_value} is too small for Pattern 1 questions.")
    return rng.choice(candidates)


def generate_pattern1(max_value: int, rng: random.Random) -> WordProblem:
    a, b, same_as_second = _pick_same_as_numbers(max_value, rng)
    total = (a + 2 * b) if same_as_second else (2 * a + b)

    scenario = rng.choice(["fruit_kg", "grocery_kg", "stationery", "toys", "vegetables"])

    if scenario == "fruit_kg":
        person = rng.choice(["Mom", "Dad", "Grandma", "Auntie"])
        f1, f2, f3 = rng.sample(
            ["apples", "pears", "bananas", "oranges", "mangoes", "grapes", "peaches"], 3
        )
        ref = f2 if same_as_second else f1
        text = (
            f"{person} buys {a} kg of {f1} and {b} kg of {f2}, plus some {f3} "
            f"of the same weight as the {ref}. "
            f"How many kilograms of fruit does {person} buy in total?"
        )
        return WordProblem(1, text, "kg", total)

    if scenario == "grocery_kg":
        person = rng.choice(["Mom", "Dad", "Grandpa", "Uncle"])
        g1, g2, g3 = rng.sample(["rice", "flour", "sugar", "beans", "oats"], 3)
        ref = g2 if same_as_second else g1
        text = (
            f"{person} buys {a} kg of {g1} and {b} kg of {g2}, plus some {g3} "
            f"of the same weight as the {ref}. "
            f"How many kilograms of groceries does {person} buy in total?"
        )
        return WordProblem(1, text, "kg", total)

    if scenario == "stationery":
        name, subj = rng.choice(
            [("Lily", "She"), ("Emma", "She"), ("Maya", "She"), ("Noah", "He"), ("Leo", "He")]
        )
        item = rng.choice(["pencils", "crayons", "markers", "ribbons", "buttons"])
        c1, c2, c3 = rng.sample(["red", "blue", "green", "yellow", "purple"], 3)
        ref = f"{c2} {item}" if same_as_second else f"{c1} {item}"
        text = (
            f"{name} has {a} {c1} {item} and {b} {c2} {item}. "
            f"{subj} also has the same number of {c3} {item} as {ref}. "
            f"How many {item} does {name} have in total?"
        )
        return WordProblem(1, text, item, total)

    if scenario == "toys":
        name, subj = rng.choice(
            [("Ben", "He"), ("Sam", "He"), ("Ethan", "He"), ("Chloe", "She"), ("Zoe", "She")]
        )
        t1, t2, t3 = rng.sample(
            ["toy cars", "toy trains", "toy buses", "toy planes", "toy boats"], 3
        )
        ref = t2 if same_as_second else t1
        text = (
            f"{name} has {a} {t1} and {b} {t2}. "
            f"{subj} also has the same number of {t3} as {ref}. "
            f"How many toys does {name} have in total?"
        )
        return WordProblem(1, text, "toys", total)

    # vegetables
    v1, v2, v3 = rng.sample(
        ["tomatoes", "carrots", "potatoes", "cucumbers", "onions"], 3
    )
    ref = v2 if same_as_second else v1
    text = (
        f"A farmer picks {a} baskets of {v1} and {b} baskets of {v2}, "
        f"plus the same number of baskets of {v3} as {ref}. "
        f"How many baskets of vegetables does the farmer pick in total?"
    )
    return WordProblem(1, text, "baskets", total)


# ---------------------------------------------------------------------------
# Pattern 2: "More than / Fewer than" + Total
# ---------------------------------------------------------------------------

def _pick_more_than_numbers(max_value: int, rng: random.Random) -> tuple[int, int]:
    """Return (a, diff) such that a >= 2, diff >= 2, and a + (a + diff) <= max_value."""
    candidates = [
        (a, d)
        for a in range(2, max_value)
        for d in range(2, max_value)
        if 2 * a + d <= max_value
    ]
    if not candidates:
        raise ValueError(f"max_value={max_value} is too small for Pattern 2 (more than).")
    return rng.choice(candidates)


def _pick_fewer_than_numbers(max_value: int, rng: random.Random) -> tuple[int, int]:
    """Return (a, diff) such that a - diff >= 2, diff >= 2, and a + (a - diff) <= max_value."""
    candidates = [
        (a, d)
        for a in range(4, max_value)
        for d in range(2, a - 1)
        if 2 * a - d <= max_value
    ]
    if not candidates:
        raise ValueError(f"max_value={max_value} is too small for Pattern 2 (fewer than).")
    return rng.choice(candidates)


def generate_pattern2(max_value: int, rng: random.Random) -> WordProblem:
    scenario = rng.choice(["cookies_more", "reading_fewer", "flowers_more", "marbles_fewer", "stars"])
    name, subj = rng.choice(
        [
            ("Emma", "She"), ("Mia", "She"), ("Grace", "She"),
            ("Sam", "He"), ("Ryan", "He"), ("Lucas", "He"),
        ]
    )

    if scenario == "cookies_more":
        a, d = _pick_more_than_numbers(max_value, rng)
        f1, f2 = rng.sample(["chocolate", "butter", "vanilla", "oatmeal", "strawberry"], 2)
        treat = rng.choice(["cookies", "cupcakes", "muffins"])
        text = (
            f"{name} bakes {a} {f1} {treat}. "
            f"{subj} bakes {d} more {f2} {treat} than {f1} {treat}. "
            f"How many {treat} does {name} bake in total?"
        )
        return WordProblem(2, text, treat, 2 * a + d)

    if scenario == "reading_fewer":
        a, d = _pick_fewer_than_numbers(max_value, rng)
        text = (
            f"{name} reads {a} pages of a storybook in the morning. "
            f"In the afternoon, {subj.lower()} reads {d} fewer pages than in the morning. "
            f"How many pages does {name} read in total?"
        )
        return WordProblem(2, text, "pages", 2 * a - d)

    if scenario == "flowers_more":
        a, d = _pick_more_than_numbers(max_value, rng)
        fl1, fl2 = rng.sample(["roses", "tulips", "daisies", "sunflowers", "lilies"], 2)
        text = (
            f"{name} picks {a} {fl1} in the garden. "
            f"{subj} picks {d} more {fl2} than {fl1}. "
            f"How many flowers does {name} pick in total?"
        )
        return WordProblem(2, text, "flowers", 2 * a + d)

    if scenario == "marbles_fewer":
        a, d = _pick_fewer_than_numbers(max_value, rng)
        c1, c2 = rng.sample(["red", "blue", "green", "yellow", "white"], 2)
        item = rng.choice(["marbles", "shells", "beads"])
        text = (
            f"{name} collects {a} {c1} {item}. "
            f"{subj} collects {d} fewer {c2} {item} than {c1} {item}. "
            f"How many {item} does {name} collect in total?"
        )
        return WordProblem(2, text, item, 2 * a - d)

    # paper stars / paper cranes (randomly more or fewer)
    item = rng.choice(["paper stars", "paper cranes", "paper planes"])
    if rng.random() < 0.5:
        a, d = _pick_more_than_numbers(max_value, rng)
        comp = "more"
        total = 2 * a + d
    else:
        a, d = _pick_fewer_than_numbers(max_value, rng)
        comp = "fewer"
        total = 2 * a - d
    text = (
        f"{name} folds {a} {item} on Saturday. "
        f"On Sunday, {subj.lower()} folds {d} {comp} {item} than on Saturday. "
        f"How many {item} does {name} fold in total?"
    )
    return WordProblem(2, text, item, total)


# ---------------------------------------------------------------------------
# Pattern 3: Combine & Take Away / Find the Rest
# ---------------------------------------------------------------------------

def _pick_combine_take_away(max_value: int, rng: random.Random) -> tuple[int, int, int]:
    """Return (a, b, c) with a >= 2, b >= 2, c >= 2, a + b <= max_value, a + b - c >= 2."""
    candidates = [
        (a, b, c)
        for a in range(2, max_value - 1)
        for b in range(2, max_value - a + 1)
        for c in range(2, a + b - 1)
    ]
    if not candidates:
        raise ValueError(f"max_value={max_value} is too small for Pattern 3.")
    return rng.choice(candidates)


def _pick_find_rest(max_value: int, rng: random.Random) -> tuple[int, int, int]:
    """Return (total, a, b) with total <= max_value, a >= 2, b >= 2, total - a - b >= 2."""
    candidates = [
        (total, a, b)
        for total in range(6, max_value + 1)
        for a in range(2, total - 3)
        for b in range(2, total - a - 1)
    ]
    if not candidates:
        raise ValueError(f"max_value={max_value} is too small for Pattern 3 (find rest).")
    return rng.choice(candidates)


def generate_pattern3(max_value: int, rng: random.Random) -> WordProblem:
    scenario = rng.choice(["farm", "stickers", "balloons_rest", "books_rest", "bus"])
    name, subj, poss = rng.choice(
        [
            ("Mia", "She", "her"), ("Ava", "She", "her"), ("Sophie", "She", "her"),
            ("Jack", "He", "his"), ("Owen", "He", "his"), ("Daniel", "He", "his"),
        ]
    )

    if scenario == "farm":
        a, b, c = _pick_combine_take_away(max_value, rng)
        a1, a2, group, place_intro, place_ref, verb = rng.choice(
            [
                ("ducks", "chickens", "birds", "on a farm", "on the farm", "walk away"),
                ("sparrows", "pigeons", "birds", "in a tree", "in the tree", "fly away"),
                ("frogs", "turtles", "animals", "in a pond", "in the pond", "swim away"),
                ("goats", "sheep", "animals", "in a field", "in the field", "walk away"),
            ]
        )
        text = (
            f"There are {a} {a1} and {b} {a2} {place_intro}. "
            f"Later, {c} {group} {verb}. "
            f"How many {group} are left {place_ref}?"
        )
        return WordProblem(3, text, group, a + b - c)

    if scenario == "stickers":
        a, b, c = _pick_combine_take_away(max_value, rng)
        item = rng.choice(["stickers", "cards", "stamps", "sweets"])
        text = (
            f"{name} has {a} {item}. "
            f"{subj} buys {b} more {item} and gives {c} {item} to {poss} friend. "
            f"How many {item} does {name} have left?"
        )
        return WordProblem(3, text, item, a + b - c)

    if scenario == "balloons_rest":
        total, a, b = _pick_find_rest(max_value, rng)
        c1, c2, c3 = rng.sample(["red", "yellow", "blue", "green", "pink"], 3)
        item = rng.choice(["balloons", "balls", "blocks"])
        container = rng.choice(["A shop", "A box", "A basket"])
        text = (
            f"{container} has {total} {item} in total. "
            f"{a} are {c1}, {b} are {c2}, and the rest are {c3}. "
            f"How many {c3} {item} are there?"
        )
        return WordProblem(3, text, f"{c3} {item}", total - a - b)

    if scenario == "books_rest":
        total, a, b = _pick_find_rest(max_value, rng)
        k1, k2, k3 = rng.sample(["storybooks", "comic books", "picture books", "science books"], 3)
        text = (
            f"A shelf has {total} books in total. "
            f"{a} are {k1}, {b} are {k2}, and the rest are {k3}. "
            f"How many {k3} are on the shelf?"
        )
        return WordProblem(3, text, k3, total - a - b)

    # bus
    a, b, c = _pick_combine_take_away(max_value, rng)
    text = (
        f"There are {a} children on a school bus. "
        f"At the first stop, {b} more children get on. "
        f"At the next stop, {c} children get off. "
        f"How many children are on the bus now?"
    )
    return WordProblem(3, text, "children", a + b - c)


PATTERN_GENERATORS: list[Callable[[int, random.Random], WordProblem]] = [
    generate_pattern1,
    generate_pattern2,
    generate_pattern3,
]


def generate_page_problems(
    max_value: int,
    rng: random.Random,
    shuffle_patterns: bool = False,
) -> list[WordProblem]:
    """Generate 3 unique word problems on one page (1 from each of the 3 patterns)."""
    problems: list[WordProblem] = []
    seen_texts: set[str] = set()

    for gen in PATTERN_GENERATORS:
        for _ in range(100):
            prob = gen(max_value, rng)
            if prob.text not in seen_texts:
                seen_texts.add(prob.text)
                problems.append(prob)
                break
        else:
            raise RuntimeError("Could not generate a unique word problem.")

    if shuffle_patterns:
        rng.shuffle(problems)

    assert len({p.text for p in problems}) == len(problems), "Duplicate question on page!"
    return problems


# ---------------------------------------------------------------------------
# Pure-Python Monochrome A4 PDF 1.4 Writer
# ---------------------------------------------------------------------------

def pdf_escape(text: str) -> bytes:
    raw = text.encode("cp1252")
    out = bytearray()
    for byte in raw:
        if byte in (ord("\\"), ord("("), ord(")")):
            out.append(ord("\\"))
        out.append(byte)
    return bytes(out)


class MonochromeA4PDF:
    """Minimal pure-Python monochrome A4 PDF 1.4 writer using Standard 14 Helvetica fonts."""

    def __init__(self) -> None:
        self._page_streams: list[bytes] = []

    def add_page(self, commands: Iterable[bytes]) -> None:
        self._page_streams.append(b"\n".join(commands) + b"\n")

    @staticmethod
    def cmd_text(x: float, y: float, text: str, font: str = "F1", size: float = 12.0) -> bytes:
        escaped = pdf_escape(text)
        return (
            b"BT "
            + f"/{font} {size:.2f} Tf 1 0 0 1 {x:.2f} {y:.2f} Tm (".encode("ascii")
            + escaped
            + b") Tj ET"
        )

    @staticmethod
    def cmd_line(x1: float, y1: float, x2: float, y2: float, width: float = 0.75) -> bytes:
        return f"{width:.2f} w {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S".encode("ascii")

    @staticmethod
    def cmd_dashed_line(x1: float, y1: float, x2: float, y2: float, width: float = 0.6) -> bytes:
        return (
            f"q [3 3] 0 d {width:.2f} w {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S Q"
        ).encode("ascii")

    def to_bytes(self) -> bytes:
        objects: list[bytes] = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"",  # Pages placeholder
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
        ]

        page_obj_ids: list[int] = []
        for stream in self._page_streams:
            stream_id = len(objects) + 1
            objects.append(
                f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
                + stream
                + b"endstream"
            )
            page_id = len(objects) + 1
            objects.append(
                (
                    f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {A4_WIDTH:.2f} {A4_HEIGHT:.2f}] "
                    f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                    f"/Contents {stream_id} 0 R >>"
                ).encode("ascii")
            )
            page_obj_ids.append(page_id)

        kids = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
        objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_ids)} >>".encode(
            "ascii"
        )

        buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets: list[int] = [0]
        for idx, obj in enumerate(objects, start=1):
            offsets.append(len(buf))
            buf.extend(f"{idx} 0 obj\n".encode("ascii"))
            buf.extend(obj)
            buf.extend(b"\nendobj\n")

        xref_offset = len(buf)
        buf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
        buf.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

        buf.extend(
            (
                f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
                f"startxref\n{xref_offset}\n%%EOF\n"
            ).encode("ascii")
        )
        return bytes(buf)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.to_bytes())


def render_word_problem_page(
    pdf: MonochromeA4PDF,
    problems: list[WordProblem],
    page_num: int,
    total_pages: int,
    title: str,
    subtitle: str,
    font_size: float = 16.5,
) -> None:
    """Render 3 large-print P1 word problems on a monochrome A4 page."""
    cmds: list[bytes] = [b"0 g 0 G"]  # Strictly black ink (no color)

    margin_x = 46.0
    margin_top = 46.0
    margin_bottom = 42.0
    usable_w = A4_WIDTH - 2 * margin_x

    # Header
    y_title = A4_HEIGHT - margin_top
    cmds.append(pdf.cmd_text(margin_x, y_title, title, font="F2", size=20.0))
    cmds.append(pdf.cmd_text(margin_x, y_title - 20.0, subtitle, font="F1", size=12.0))

    # Student info line
    y_info = y_title - 48.0
    cmds.append(pdf.cmd_text(margin_x, y_info, "Name:", font="F2", size=12.0))
    cmds.append(pdf.cmd_line(margin_x + 42.0, y_info - 2.0, margin_x + 230.0, y_info - 2.0, 0.75))

    date_x = margin_x + 248.0
    cmds.append(pdf.cmd_text(date_x, y_info, "Date:", font="F2", size=12.0))
    cmds.append(pdf.cmd_line(date_x + 36.0, y_info - 2.0, date_x + 140.0, y_info - 2.0, 0.75))

    score_x = margin_x + 400.0
    cmds.append(pdf.cmd_text(score_x, y_info, "Score:", font="F2", size=12.0))
    cmds.append(pdf.cmd_line(score_x + 42.0, y_info - 2.0, score_x + 76.0, y_info - 2.0, 0.75))
    cmds.append(pdf.cmd_text(score_x + 80.0, y_info, f"/ {len(problems)}", font="F2", size=12.0))

    # Divider under header
    y_divider = y_info - 14.0
    cmds.append(pdf.cmd_line(margin_x, y_divider, A4_WIDTH - margin_x, y_divider, 1.1))

    # Divide remaining body height evenly across the 3 questions
    body_top = y_divider - 12.0
    body_bottom = margin_bottom + 16.0
    slot_h = (body_top - body_bottom) / len(problems)

    num_indent = 28.0
    text_max_w = usable_w - num_indent
    line_leading = font_size * 1.48

    for idx, prob in enumerate(problems):
        slot_top = body_top - idx * slot_h
        slot_bottom = slot_top - slot_h

        # Question number + wrapped large-print text
        y_q = slot_top - 18.0
        cmds.append(pdf.cmd_text(margin_x, y_q, f"{idx + 1}.", font="F2", size=font_size))

        lines = wrap_text(prob.text, max_width=text_max_w, font_size=font_size, bold=False)
        for line_i, line in enumerate(lines):
            cmds.append(
                pdf.cmd_text(
                    margin_x + num_indent,
                    y_q - line_i * line_leading,
                    line,
                    font="F1",
                    size=font_size,
                )
            )

        # Answer line near the bottom of this question's working area
        y_ans = slot_bottom + 24.0
        ans_label = "Answer:"
        ans_size = 14.5
        ans_x = margin_x + num_indent
        cmds.append(pdf.cmd_text(ans_x, y_ans, ans_label, font="F2", size=ans_size))

        line_start = ans_x + measure_text(ans_label, ans_size, bold=True) + 10.0
        line_end = line_start + 120.0
        cmds.append(pdf.cmd_line(line_start, y_ans - 2.5, line_end, y_ans - 2.5, 0.9))

        if prob.unit:
            cmds.append(pdf.cmd_text(line_end + 8.0, y_ans, prob.unit, font="F1", size=ans_size))

        # Subtle dashed separator between questions (not after the last one)
        if idx < len(problems) - 1:
            cmds.append(
                pdf.cmd_dashed_line(margin_x, slot_bottom + 4.0, A4_WIDTH - margin_x, slot_bottom + 4.0, 0.6)
            )

    # Footer
    if total_pages > 1:
        footer_y = margin_bottom - 10.0
        cmds.append(
            pdf.cmd_line(margin_x, footer_y + 14.0, A4_WIDTH - margin_x, footer_y + 14.0, 0.5)
        )
        cmds.append(
            pdf.cmd_text(
                margin_x,
                footer_y,
                f"Page {page_num} of {total_pages}",
                font="F1",
                size=10.0,
            )
        )

    pdf.add_page(cmds)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a large-print monochrome A4 PDF with 3 P1 word problems (1 per pattern)."
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "p1_word_problems.pdf",
        help="Output PDF file path (default: p1/p1_word_problems.pdf)",
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=1,
        help="Number of A4 pages to generate (default: 1)",
    )
    parser.add_argument(
        "--max",
        dest="max_value",
        type=int,
        default=20,
        help="Maximum total value for P1 word problems (default: 20)",
    )
    parser.add_argument(
        "--font-size",
        type=float,
        default=16.5,
        help="Question font size in points (default: 16.5)",
    )
    parser.add_argument(
        "--shuffle",
        action="store_true",
        help="Randomize the order of the 3 patterns on each page",
    )
    parser.add_argument(
        "--title",
        type=str,
        default="Primary 1 Mathematics",
        help="Worksheet title printed at the top of the page",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional random seed for reproducible output",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.pages < 1:
        raise SystemExit("--pages must be at least 1")
    if args.max_value < 8:
        raise SystemExit("--max must be at least 8")

    rng = random.Random(args.seed)
    subtitle = f"Word Problems (Within {args.max_value})"

    pdf = MonochromeA4PDF()
    for page_num in range(1, args.pages + 1):
        problems = generate_page_problems(
            max_value=args.max_value,
            rng=rng,
            shuffle_patterns=args.shuffle,
        )
        render_word_problem_page(
            pdf=pdf,
            problems=problems,
            page_num=page_num,
            total_pages=args.pages,
            title=args.title,
            subtitle=subtitle,
            font_size=args.font_size,
        )

    pdf.save(args.output)
    print(f"Generated {args.output} ({args.pages} page(s), 3 word problems/page).")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate monochrome A4 PDF addition & subtraction worksheets for Primary 1 (P1) students.

Uses only the Python standard library (zero external dependencies).
Guarantees no duplicate questions on the same page.
"""

from __future__ import annotations

import argparse
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

# A4 dimensions in PDF points (1 pt = 1/72 inch; A4 = 210 mm x 297 mm)
A4_WIDTH = 595.28
A4_HEIGHT = 841.89

# Approximate character width ratios for Helvetica (relative to font size)
# Used for neat right-aligned numbers and clean spacing.
HELVETICA_DIGIT_WIDTH = 0.556


@dataclass(frozen=True)
class Question:
    left: int
    op: str  # "+" or "-"
    right: int

    @property
    def answer(self) -> int:
        return self.left + self.right if self.op == "+" else self.left - self.right

    def dedup_key(self, deduplicate_commutative: bool = True) -> tuple[str, int, int]:
        """Return canonical key used to prevent duplicates on a page."""
        if self.op == "+" and deduplicate_commutative:
            a, b = sorted((self.left, self.right))
            return ("+", a, b)
        return (self.op, self.left, self.right)

    def format_text(self) -> str:
        # Use WinAnsi en-dash (\x96) in PDF for a clearer minus sign; ASCII "-" for plain text
        return f"{self.left} {self.op} {self.right} ="


def build_question_pools(
    max_value: int,
    allow_zero: bool = False,
    allow_zero_result: bool = True,
    deduplicate_commutative: bool = True,
) -> tuple[list[Question], list[Question]]:
    """Build pools of unique P1 addition and subtraction questions within [0, max_value]."""
    min_operand = 0 if allow_zero else 1

    add_seen: set[tuple[str, int, int]] = set()
    add_pool: list[Question] = []
    for a in range(min_operand, max_value + 1):
        for b in range(min_operand, max_value - a + 1):
            q = Question(a, "+", b)
            key = q.dedup_key(deduplicate_commutative=deduplicate_commutative)
            if key not in add_seen:
                add_seen.add(key)
                add_pool.append(q)

    sub_pool: list[Question] = []
    for a in range(min_operand, max_value + 1):
        max_b = a if allow_zero_result else a - 1
        for b in range(min_operand, max_b + 1):
            sub_pool.append(Question(a, "-", b))

    return add_pool, sub_pool


def generate_page_questions(
    count: int,
    max_value: int,
    mode: str,
    rng: random.Random,
    allow_zero: bool = False,
    allow_zero_result: bool = True,
    deduplicate_commutative: bool = True,
) -> list[Question]:
    """Generate `count` unique questions for a single page."""
    add_pool, sub_pool = build_question_pools(
        max_value=max_value,
        allow_zero=allow_zero,
        allow_zero_result=allow_zero_result,
        deduplicate_commutative=deduplicate_commutative,
    )

    if mode == "add":
        if len(add_pool) < count:
            raise ValueError(
                f"Only {len(add_pool)} unique addition questions exist for max={max_value}, "
                f"cannot generate {count} per page."
            )
        selected = rng.sample(add_pool, count)
    elif mode == "sub":
        if len(sub_pool) < count:
            raise ValueError(
                f"Only {len(sub_pool)} unique subtraction questions exist for max={max_value}, "
                f"cannot generate {count} per page."
            )
        selected = rng.sample(sub_pool, count)
    else:  # mixed
        total_available = len(add_pool) + len(sub_pool)
        if total_available < count:
            raise ValueError(
                f"Only {total_available} unique questions exist for max={max_value}, "
                f"cannot generate {count} per page."
            )
        # Aim for a balanced 50/50 split of addition and subtraction
        add_target = count // 2
        sub_target = count - add_target
        if add_target > len(add_pool):
            add_target = len(add_pool)
            sub_target = count - add_target
        elif sub_target > len(sub_pool):
            sub_target = len(sub_pool)
            add_target = count - sub_target

        selected = rng.sample(add_pool, add_target) + rng.sample(sub_pool, sub_target)

    # Randomize operand order for addition if commutative deduplication folded (a, b) into a <= b
    final_questions: list[Question] = []
    for q in selected:
        if q.op == "+" and deduplicate_commutative and q.left != q.right and rng.random() < 0.5:
            final_questions.append(Question(q.right, "+", q.left))
        else:
            final_questions.append(q)

    rng.shuffle(final_questions)

    # Defensive verification: guarantee zero duplicates on the page
    keys = [q.dedup_key(deduplicate_commutative=deduplicate_commutative) for q in final_questions]
    assert len(keys) == len(set(keys)), "Duplicate question detected on the same page!"
    assert len(final_questions) == len(set(final_questions)), "Exact duplicate detected!"

    return final_questions


def pdf_escape(text: str) -> bytes:
    """Encode text using WinAnsi (cp1252) and escape PDF literal string delimiters."""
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
    def cmd_rect(x: float, y: float, w: float, h: float, width: float = 0.75) -> bytes:
        return f"{width:.2f} w {x:.2f} {y:.2f} {w:.2f} {h:.2f} re S".encode("ascii")

    def to_bytes(self) -> bytes:
        objects: list[bytes] = []

        # Object 1: Catalog
        objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")

        # Object 2: Pages placeholder (filled after creating page objects)
        objects.append(b"")

        # Object 3: Helvetica (F1)
        objects.append(
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
        )

        # Object 4: Helvetica-Bold (F2)
        objects.append(
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"
        )

        page_obj_ids: list[int] = []
        for stream in self._page_streams:
            stream_obj_id = len(objects) + 1
            stream_obj = (
                f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
                + stream
                + b"endstream"
            )
            objects.append(stream_obj)

            page_obj_id = len(objects) + 1
            page_obj = (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {A4_WIDTH:.2f} {A4_HEIGHT:.2f}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
                f"/Contents {stream_obj_id} 0 R >>"
            ).encode("ascii")
            objects.append(page_obj)
            page_obj_ids.append(page_obj_id)

        kids = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
        objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_ids)} >>".encode(
            "ascii"
        )

        buf = bytearray()
        buf.extend(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")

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


def render_worksheet_page(
    pdf: MonochromeA4PDF,
    questions: list[Question],
    page_num: int,
    total_pages: int,
    cols: int,
    rows: int,
    title: str,
    subtitle: str,
    answer_box: bool = False,
) -> None:
    """Render one monochrome A4 worksheet page."""
    cmds: list[bytes] = [b"0 g 0 G"]  # Strictly black ink (no color)

    margin_x = 48.0
    margin_top = 46.0
    margin_bottom = 42.0
    usable_w = A4_WIDTH - 2 * margin_x

    # Title
    y_title = A4_HEIGHT - margin_top
    cmds.append(pdf.cmd_text(margin_x, y_title, title, font="F2", size=17.0))
    cmds.append(pdf.cmd_text(margin_x, y_title - 18.0, subtitle, font="F1", size=10.5))

    # Student info line: Name / Date / Score
    y_info = y_title - 44.0
    cmds.append(pdf.cmd_text(margin_x, y_info, "Name:", font="F2", size=11.0))
    cmds.append(pdf.cmd_line(margin_x + 40.0, y_info - 2.0, margin_x + 230.0, y_info - 2.0, 0.7))

    date_x = margin_x + 250.0
    cmds.append(pdf.cmd_text(date_x, y_info, "Date:", font="F2", size=11.0))
    cmds.append(pdf.cmd_line(date_x + 34.0, y_info - 2.0, date_x + 135.0, y_info - 2.0, 0.7))

    score_x = margin_x + 392.0
    cmds.append(pdf.cmd_text(score_x, y_info, "Score:", font="F2", size=11.0))
    cmds.append(pdf.cmd_line(score_x + 40.0, y_info - 2.0, score_x + 76.0, y_info - 2.0, 0.7))
    cmds.append(pdf.cmd_text(score_x + 80.0, y_info, f"/ {len(questions)}", font="F2", size=11.0))

    # Divider under header
    y_divider = y_info - 14.0
    cmds.append(pdf.cmd_line(margin_x, y_divider, A4_WIDTH - margin_x, y_divider, 1.0))

    # Grid layout for questions
    grid_top = y_divider - 32.0
    grid_bottom = margin_bottom + 24.0
    grid_height = grid_top - grid_bottom
    row_step = grid_height / max(rows, 1)

    col_gap = 22.0 if cols >= 3 else 36.0
    col_width = (usable_w - col_gap * (cols - 1)) / cols

    # Choose comfortable font size for P1 students
    font_size = 15.0 if cols <= 2 else 13.5
    if rows > 18:
        font_size = min(font_size, 12.5)
    num_size = max(9.5, font_size - 3.5)

    # Calculate neat fixed offsets inside each column
    digit_w = font_size * HELVETICA_DIGIT_WIDTH
    max_digits = max(
        (len(str(max(q.left, q.right))) for q in questions),
        default=2,
    )
    num_col_w = 24.0 if cols <= 2 else 21.0
    operand_w = max(max_digits, 2) * digit_w
    op_gap = font_size * 0.45
    op_glyph_w = font_size * 0.58
    eq_gap = font_size * 0.45
    eq_w = font_size * 0.60

    # Fill column by column (natural reading order top-to-bottom per column)
    for idx, q in enumerate(questions):
        col = idx // rows
        row = idx % rows
        if col >= cols:
            break

        x0 = margin_x + col * (col_width + col_gap)
        y = grid_top - row * row_step

        # Question number (e.g. "1.")
        q_label = f"{idx + 1}."
        cmds.append(pdf.cmd_text(x0, y + 1.0, q_label, font="F1", size=num_size))

        # Right-align left operand for clean visual alignment
        left_str = str(q.left)
        x_left_right = x0 + num_col_w + operand_w
        x_left = x_left_right - len(left_str) * digit_w
        cmds.append(pdf.cmd_text(x_left, y, left_str, font="F1", size=font_size))

        # Operator (+ or en-dash minus sign) with symmetrical padding
        op_display = "+" if q.op == "+" else "\u2013"
        x_op = x_left_right + op_gap
        cmds.append(pdf.cmd_text(x_op, y, op_display, font="F2", size=font_size))

        # Right-align right operand
        right_str = str(q.right)
        x_right_right = x_op + op_glyph_w + op_gap + operand_w
        x_right = x_right_right - len(right_str) * digit_w
        cmds.append(pdf.cmd_text(x_right, y, right_str, font="F1", size=font_size))

        # Equals sign
        x_eq = x_right_right + eq_gap
        cmds.append(pdf.cmd_text(x_eq, y, "=", font="F1", size=font_size))

        # Answer blank (line or box)
        x_ans_start = x_eq + eq_w + font_size * 0.35
        x_ans_end = min(x0 + col_width - 4.0, x_ans_start + (52.0 if cols <= 2 else 44.0))
        if answer_box:
            box_h = font_size * 1.45
            cmds.append(
                pdf.cmd_rect(
                    x_ans_start,
                    y - font_size * 0.28,
                    x_ans_end - x_ans_start,
                    box_h,
                    width=0.75,
                )
            )
        else:
            cmds.append(pdf.cmd_line(x_ans_start, y - 2.5, x_ans_end, y - 2.5, width=0.8))

    # Footer
    footer_y = margin_bottom - 10.0
    cmds.append(pdf.cmd_line(margin_x, footer_y + 14.0, A4_WIDTH - margin_x, footer_y + 14.0, 0.5))
    cmds.append(
        pdf.cmd_text(
            margin_x,
            footer_y,
            f"Worksheet {page_num} of {total_pages}",
            font="F1",
            size=9.5,
        )
    )

    pdf.add_page(cmds)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate monochrome A4 PDF addition & subtraction worksheets for P1 students."
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "p1_math_worksheet.pdf",
        help="Output PDF file path (default: p1/p1_math_worksheet.pdf)",
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=1,
        help="Number of worksheet pages to generate (default: 1)",
    )
    parser.add_argument(
        "--cols",
        type=int,
        default=3,
        help="Number of question columns per page (default: 3)",
    )
    parser.add_argument(
        "--rows",
        type=int,
        default=15,
        help="Number of question rows per column (default: 15, i.e. 45 questions/page)",
    )
    parser.add_argument(
        "--max",
        dest="max_value",
        type=int,
        default=20,
        help="Maximum number / sum for P1 questions (default: 20; e.g. 10, 20, or 100)",
    )
    parser.add_argument(
        "--mode",
        choices=("mixed", "add", "sub"),
        default="mixed",
        help="Question type: mixed, add, or sub (default: mixed)",
    )
    parser.add_argument(
        "--allow-zero",
        action="store_true",
        help="Allow 0 as an operand (e.g. 5 + 0 or 5 - 0)",
    )
    parser.add_argument(
        "--no-zero-result",
        action="store_true",
        help="Disallow subtraction questions whose answer is 0 (e.g. 7 - 7)",
    )
    parser.add_argument(
        "--allow-commutative",
        action="store_true",
        help="Allow commutative addition pairs like 3 + 5 and 5 + 3 on the same page",
    )
    parser.add_argument(
        "--answer-box",
        action="store_true",
        help="Draw boxes instead of underlines for answers",
    )
    parser.add_argument(
        "--title",
        type=str,
        default="Primary 1 Mathematics",
        help="Worksheet title printed at the top of each page",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional random seed for reproducible worksheets",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.pages < 1:
        raise SystemExit("--pages must be at least 1")
    if args.cols < 1 or args.rows < 1:
        raise SystemExit("--cols and --rows must be at least 1")
    if args.max_value < 2:
        raise SystemExit("--max must be at least 2")

    rng = random.Random(args.seed)
    per_page = args.cols * args.rows

    mode_label = {
        "mixed": "Addition & Subtraction",
        "add": "Addition",
        "sub": "Subtraction",
    }[args.mode]
    subtitle = f"{mode_label} (Within {args.max_value})"

    pdf = MonochromeA4PDF()

    for page_num in range(1, args.pages + 1):
        questions = generate_page_questions(
            count=per_page,
            max_value=args.max_value,
            mode=args.mode,
            rng=rng,
            allow_zero=args.allow_zero,
            allow_zero_result=not args.no_zero_result,
            deduplicate_commutative=not args.allow_commutative,
        )
        render_worksheet_page(
            pdf=pdf,
            questions=questions,
            page_num=page_num,
            total_pages=args.pages,
            cols=args.cols,
            rows=args.rows,
            title=args.title,
            subtitle=subtitle,
            answer_box=args.answer_box,
        )

    pdf.save(args.output)
    print(
        f"Generated {args.output} "
        f"({args.pages} worksheet page(s), {per_page} unique questions/page)."
    )


if __name__ == "__main__":
    main()

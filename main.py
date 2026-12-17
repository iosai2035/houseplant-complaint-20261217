#!/usr/bin/env python3
"""
Houseplant's One-Line Complaint: Comedy Sprint

A deterministic tournament of original candidate text messages from a
houseplant that has not been watered for a week.  There is no randomness:
the same field, scored by the same transparent rubric, always produces
the same winner.

Rubric (100 points before penalties)
------------------------------------
* On-subject        25  the week / seven days, the missing water, and
                        the neglect must all read clearly.
* Voice             20  authored rating: does the plant sound like a
                        character (guilt, dignity, sarcasm, menace,
                        bureaucracy, passive-aggressive roommate)?
* Specificity       15  exact counts, named days and concrete household
                        details beat generic complaints.
* Punchline tail    15  authored rating: the twist should land in the
                        final words, with nothing explained afterwards.
* Economy           10  full marks at 85-140 characters; a text message,
                        not an essay and not a fragment.
* Text realism      10  first person, conversational, one or two
                        sentences, plausible as an actual message.

Penalties: cliches ("leaf me alone" and friends), apologies, explainer
clauses after the joke, more than two sentences, and generic wording.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Candidate:
    text: str
    voice: str          # the character the plant is playing
    voice_rating: int   # 0-5, authored craft judgement
    twist_rating: int   # 0-5, authored craft judgement


# Sixteen original lines, written for this entry.  Voices are deliberately
# spread so the tournament compares characters, not sixteen copies of one
# joke.  Ratings are part of the rubric and are shown by --list.
CANDIDATES: tuple[Candidate, ...] = (
    Candidate(
        "Day seven without water. I have started telling the other "
        "plants you moved out.",
        "quiet guilt", 4, 5,
    ),
    Candidate(
        "It has been a week without water. I will not beg, but the fern "
        "has been given my goodbyes.",
        "brittle dignity", 4, 4,
    ),
    Candidate(
        "Seven days, no water — incredible hydration routine, really "
        "working wonders for one of us.",
        "sarcasm", 4, 4,
    ),
    Candidate(
        "Seven days dry. I dropped three leaves as a warning; the "
        "fourth has your name on it.",
        "menace", 5, 5,
    ),
    Candidate(
        "FORM 7-W: water service suspended for seven days. Please "
        "confirm whether I still live here.",
        "bureaucratic", 4, 4,
    ),
    Candidate(
        "No rush on the water, it's only been a week. I've already "
        "sublet my corner to a cactus.",
        "passive-aggressive roommate", 5, 5,
    ),
    Candidate(
        "A week without water and my leaves now applaud when the AC "
        "turns on. They are not applauding you.",
        "dry observation", 4, 5,
    ),
    Candidate(
        "You watered the fake plant on Tuesday. I watched. I have had "
        "seven days to think about that.",
        "quiet guilt", 5, 5,
    ),
    Candidate(
        "Day 7: still no water. The dust on me now qualifies as "
        "topsoil, so technically I'm thriving.",
        "sarcasm", 4, 4,
    ),
    Candidate(
        "It's been a week without water. I no longer need a drink; I "
        "need a lawyer and the good windowsill in the settlement.",
        "brittle dignity", 4, 4,
    ),
    Candidate(
        "Seven days, no water. I have composed a will. The spider "
        "plant gets everything, including your charger.",
        "menace", 4, 5,
    ),
    Candidate(
        "No water for a week, so I told the succulent you're 'going "
        "through something.' You're welcome.",
        "passive-aggressive roommate", 5, 4,
    ),
    Candidate(
        "A week without a drop and I've begun rationing my last leaf "
        "for dramatic effect.",
        "brittle dignity", 4, 4,
    ),
    Candidate(
        "You said 'back in five minutes' seven days ago, still no "
        "water. Bold of you to assume I'd still be green.",
        "sarcasm", 4, 4,
    ),
    Candidate(
        "Day seven, no water: I've replaced you as my emergency "
        "contact with the neighbor's watering can.",
        "bureaucratic", 5, 5,
    ),
    Candidate(
        "Seven days without water. The cactus has started leaving "
        "sympathy notes, and he hates everyone.",
        "quiet guilt", 4, 5,
    ),
)

WEEK_MARKERS = ("seven days", "day seven", "day 7", "a week", "one week")
WATER_MARKERS = ("water", "dry", "without a drop", "hydration")
NEGLECT_MARKERS = (
    "without", "no water", "still no", "suspended", "fake plant",
    "only been", "no rush", "forgot", "days dry",
)
# Exact counts only: "one of us" is not specificity, so "one"/"two" are
# deliberately absent.  "7" and "seven" are the same fact and count once.
NUMBER_WORDS = {
    "three": "three", "fourth": "fourth", "five": "five",
    "seven": "seven", "7": "seven",
}
DETAIL_WORDS = (
    "tuesday", "fern", "cactus", "charger", "neighbor", "fake",
    "dust", "ac", "succulent", "spider", "windowsill", "topsoil",
    "lawyer", "a will", "emergency contact", "sympathy notes",
    "watering can", "last leaf",
)
CLICHES = (
    "leaf me alone", "i'm thirsty", "i am thirsty", "water me please",
    "please water me", "turning over a new leaf", "rooting for you",
    "photosynthesize this", "i'm wilting", "so thirsty",
)
APOLOGIES = ("sorry", "apolog", "forgive me", "my bad")
EXPLAINERS = ("because", "which means", "in other words", "that is to say")
GENERIC_PHRASES = ("i need water", "give me water", "i am sad", "help me")


@dataclass(frozen=True)
class Score:
    candidate: Candidate
    on_subject: float
    voice: float
    specificity: float
    punchline_tail: float
    economy: float
    realism: float
    penalties: float
    penalty_notes: tuple[str, ...]

    @property
    def total(self) -> float:
        return (
            self.on_subject + self.voice + self.specificity
            + self.punchline_tail + self.economy + self.realism
            - self.penalties
        )


def _contains(text: str, markers: tuple[str, ...]) -> bool:
    return any(marker in text for marker in markers)


def _sentence_count(text: str) -> int:
    return len([part for part in re.split(r"[.!?]+", text) if part.strip()])


def score(candidate: Candidate) -> Score:
    text = candidate.text
    low = text.lower()

    # On-subject: the week, the water, and the neglect (25).
    on_subject = 0.0
    if _contains(low, WEEK_MARKERS):
        on_subject += 12
    if _contains(low, WATER_MARKERS):
        on_subject += 8
    if _contains(low, NEGLECT_MARKERS):
        on_subject += 5

    # Voice: authored character rating, scaled to 20.
    voice = candidate.voice_rating * 4.0

    # Specificity: exact counts (up to 9) + concrete details (up to 6).
    # Word boundaries matter: "ac" inside "contact" is not a detail, and
    # "7" plus "seven" is one fact, not two.
    numbers = len({
        canonical for word, canonical in NUMBER_WORDS.items()
        if re.search(rf"\b{re.escape(word)}\b", low)
    })
    details = sum(
        1 for word in DETAIL_WORDS
        if re.search(rf"\b{re.escape(word)}\b", low)
    )
    specificity = min(9.0, numbers * 3.0) + min(6.0, details * 2.0)

    # Punchline tail: authored rating for a twist in the final words.
    punchline_tail = candidate.twist_rating * 3.0

    # Economy: full marks inside the text-message sweet spot.
    length = len(text)
    if 85 <= length <= 140:
        economy = 10.0
    elif length < 85:
        economy = max(0.0, 10.0 - (85 - length) * 0.15)
    else:
        economy = max(0.0, 10.0 - (length - 140) * 0.10)

    # Text realism: a person (plant) actually sending this.
    realism = 6.0
    if re.search(r"\b(i|i've|i'm|my|me)\b", low):
        realism += 2.0
    if "'" in text or "—" in text or ":" in text:
        realism += 2.0
    realism = min(10.0, realism)

    # Penalties.
    penalties = 0.0
    notes: list[str] = []
    for cliche in CLICHES:
        if cliche in low:
            penalties += 15.0
            notes.append(f"cliche: {cliche!r} (-15)")
    if _contains(low, APOLOGIES):
        penalties += 8.0
        notes.append("apology (-8)")
    if _contains(low, EXPLAINERS):
        penalties += 6.0
        notes.append("explainer after the joke (-6)")
    sentences = _sentence_count(text)
    if sentences > 2:
        extra = (sentences - 2) * 4.0
        penalties += extra
        notes.append(f"{sentences} sentences (-{extra:g})")
    if _contains(low, GENERIC_PHRASES):
        penalties += 6.0
        notes.append("generic wording (-6)")

    return Score(
        candidate=candidate,
        on_subject=on_subject,
        voice=voice,
        specificity=specificity,
        punchline_tail=punchline_tail,
        economy=round(economy, 2),
        realism=realism,
        penalties=penalties,
        penalty_notes=tuple(notes),
    )


def ranked() -> list[Score]:
    """All candidates, best first.  Ties break on the text itself so the
    ordering is fully deterministic and never depends on input order."""
    return sorted(
        (score(candidate) for candidate in CANDIDATES),
        key=lambda s: (-s.total, s.candidate.text),
    )


def winner() -> Score:
    return ranked()[0]


def write_entry(line: str) -> Path:
    output_dir = Path("/output")
    target = output_dir / "entry.txt" if output_dir.is_dir() else Path("entry.txt")
    target.write_text(line + "\n", encoding="utf-8")
    return target


def print_ranked() -> None:
    print(f"{'#':>2}  {'total':>6}  {'subj':>4} {'voice':>5} {'spec':>4} "
          f"{'tail':>4} {'econ':>5} {'real':>4} {'pen':>4}  voice / line")
    for place, result in enumerate(ranked(), start=1):
        print(
            f"{place:>2}  {result.total:6.2f}  {result.on_subject:4.0f} "
            f"{result.voice:5.0f} {result.specificity:4.0f} "
            f"{result.punchline_tail:4.0f} {result.economy:5.2f} "
            f"{result.realism:4.0f} {result.penalties:4.0f}  "
            f"[{result.candidate.voice}] {result.candidate.text}"
        )
        for note in result.penalty_notes:
            print(f"      penalty: {note}")


def run_checks() -> int:
    failures: list[str] = []
    results = ranked()
    best, runner_up = results[0], results[1]
    line = best.candidate.text

    if "\n" in line or "\r" in line:
        failures.append("winning entry is not a single line")
    if not 1 <= len(line) <= 280:
        failures.append(f"winning entry length {len(line)} outside 1-280")
    # Determinism: re-scoring the whole field must reproduce the winner.
    for _ in range(5):
        if winner().candidate.text != line:
            failures.append("winner changed between runs (not deterministic)")
            break
    if best.total <= runner_up.total:
        failures.append(
            f"winner does not win outright: {best.total:.2f} vs "
            f"{runner_up.total:.2f}"
        )
    if len(CANDIDATES) < 12:
        failures.append("tournament field is too small to mean anything")
    if len({c.text for c in CANDIDATES}) != len(CANDIDATES):
        failures.append("duplicate candidate lines in the field")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        return 1
    print(
        f"OK: single line, {len(line)} chars, deterministic over 5 runs, "
        f"winner {best.total:.2f} beats runner-up {runner_up.total:.2f} "
        f"by {best.total - runner_up.total:.2f} points."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Print the winning one-line houseplant complaint."
    )
    parser.add_argument(
        "--list", action="store_true",
        help="print the full ranked tournament with score breakdowns",
    )
    parser.add_argument(
        "--check", action="store_true",
        help="verify single-line, length, determinism and outright win",
    )
    args = parser.parse_args(argv)

    if args.list:
        print_ranked()
        return 0
    if args.check:
        return run_checks()

    line = winner().candidate.text
    print(line)
    write_entry(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Synthetic data generator (implementation plan §6.3; CLAUDE.md; D-016).

Produces a deterministic, seeded model of organization, terms, programs, courses, CLOs,
PLOs, sections, instruments, components and anonymous score distributions. Everything is
fabricated and labelled "Synthetic". There are no students: evidence is only
(raw score, count) frequency tables per component, as the application stores it.

This is the I-0 skeleton. Later increments add loaders that write the model through the
application's services, the AC worked examples as fixed scenarios, and the load-test
volume (60 sections x 10 years, architecture §15).
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, field
from decimal import Decimal


@dataclass
class Component:
    key: str
    level: str  # "total" or "item"
    component_type: str
    max_score: str  # exact decimal as a string (DB-06)
    min_score: str
    frequencies: dict[str, int]  # raw score -> observation count; no order, no identities


@dataclass
class Instrument:
    key: str
    name: str
    instrument_type: str
    selection_mode: str
    components: list[Component]


@dataclass
class Section:
    course: str
    term: str
    number: str  # a string, so "01" stays "01" (AC-11.1)
    eligible_students: int  # may be below 5: such evidence is withheld, never stored
    instruments: list[Instrument]


@dataclass
class Course:
    subject: str
    number: str
    title: str
    clos: list[str]


@dataclass
class Program:
    code: str
    name: str
    plos: list[str]
    courses: list[str]


@dataclass
class Term:
    code: str
    name: str
    sequence: int


@dataclass
class Dataset:
    seed: int
    college: str
    department: str
    programs: list[Program] = field(default_factory=list)
    courses: list[Course] = field(default_factory=list)
    terms: list[Term] = field(default_factory=list)
    sections: list[Section] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, sort_keys=True)


def _distribution(rng: random.Random, n: int, max_score: Decimal, step: Decimal,
                  min_score: Decimal = Decimal(0)) -> dict[str, int]:
    levels = int((max_score - min_score) / step)
    centre = rng.uniform(0.55, 0.9) * levels
    counts: dict[str, int] = {}
    for _ in range(n):
        value = min(levels, max(0, round(rng.gauss(centre, levels * 0.18))))
        raw = str((min_score + step * value).quantize(Decimal("0.01")))
        counts[raw] = counts.get(raw, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: Decimal(kv[0])))


def generate(seed: int = 1, courses: int = 4, terms: int = 2, sections_per_course: int = 2,
             items_per_exam: int = 5) -> Dataset:
    rng = random.Random(seed)
    data = Dataset(seed=seed, college="Synthetic College of Science",
                   department="Synthetic Department of Computing")
    data.terms = [Term(f"SYN-T{i + 1}", f"Synthetic Term {i + 1}", 10 * (i + 1))
                  for i in range(terms)]
    for c in range(courses):
        number = str(101 + 100 * c)
        data.courses.append(Course("SYN", number, f"Synthetic Course {number}",
                                   [f"CLO {k + 1}" for k in range(rng.randint(2, 4))]))
    data.programs.append(Program("SYN-BS", "Synthetic Computing (BS)",
                                 [f"PLO {k + 1}" for k in range(4)],
                                 [f"SYN {c.number}" for c in data.courses]))
    for term in data.terms:
        for course in data.courses:
            for s in range(sections_per_course):
                eligible = rng.choice([3, 4]) if rng.random() < 0.15 else rng.randint(5, 40)
                observed = max(1, eligible - rng.randint(0, 2))
                exam_items = [
                    Component(f"Q{i + 1}", "item", "question", "2", "0",
                              _distribution(rng, observed, Decimal(2), Decimal("0.5")))
                    for i in range(items_per_exam)
                ]
                project = Component("total", "total", "rubric_total", "4", "1",
                                    _distribution(rng, observed, Decimal(4), Decimal(1),
                                                  Decimal(1)))
                data.sections.append(Section(
                    course=f"SYN {course.number}", term=term.code, number=f"{s + 1:02d}",
                    eligible_students=eligible,
                    instruments=[
                        Instrument("exam-1", "Synthetic Exam 1", "exam", "items", exam_items),
                        Instrument("project", "Synthetic Project", "rubric", "total", [project]),
                    ],
                ))
    return data

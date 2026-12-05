"""Engine tests need no database. Hypothesis runs without a per-example deadline, because
exact arithmetic on large generated distributions can be slow on a busy CI runner."""

from hypothesis import settings

settings.register_profile("engine", deadline=None, max_examples=200)
settings.load_profile("engine")

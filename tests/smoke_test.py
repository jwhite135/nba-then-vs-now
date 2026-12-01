"""Runs every callback in app.py against the real cleaned data.

plotly and dash are replaced by stand-ins, so this checks the data logic and
that every column and key the app uses exists. It does not check how charts look.
Run from the project root: python3 tests/smoke_test.py
"""
import os
import sys
import types
from unittest.mock import MagicMock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def passthrough_callback(*args, **kwargs):
    return lambda func: func


class FakeApp:
    def __init__(self, *args, **kwargs):
        self.server = MagicMock()
        self.callback = passthrough_callback


def install_stubs():
    """Use real plotly/dash when present; otherwise stub them."""
    try:
        import dash  # noqa: F401
        import plotly  # noqa: F401
        return False
    except ImportError:
        pass
    for name in ["plotly", "plotly.graph_objects", "plotly.subplots", "plotly.express"]:
        sys.modules[name] = MagicMock()
    dash = types.ModuleType("dash")
    dash.Dash = FakeApp
    for name in ["Input", "Output", "State", "dash_table", "dcc", "html"]:
        setattr(dash, name, MagicMock())
    sys.modules["dash"] = dash
    return True


def main():
    stubbed = install_stubs()
    os.chdir(ROOT)
    import app
    years = [1980, 2026]
    checks = {
        "scoring": lambda: app.update_scoring(years),
        "era buttons mark": lambda: app.mark_era([1990, 1999]),
        "defense vs wins": lambda: app.update_defense_wins(years),
        "defense vs wins one decade": lambda: app.update_defense_wins([2021, 2024]),
        "defense vs wins one season": lambda: app.update_defense_wins([2026, 2026]),
        "threes": lambda: app.update_threes(years, None),
        "threes (franchise)": lambda: app.update_threes([1990, 2010], app.franchise_options[0]["value"]),
        "availability": lambda: app.update_availability(years),
        "availability before rule": lambda: app.update_availability([1990, 2010]),
        "box ts vs league": lambda: app.update_box(years, "ts_vs_league"),
        "box ts": lambda: app.update_box(years, "ts_percent"),
        "box pts": lambda: app.update_box(years, "pts_per36"),
        "box mpg": lambda: app.update_box(years, "mpg"),
        "skill": lambda: app.update_skill(years),
        "free throws": lambda: app.update_free_throws(years),
        "free throws narrow": lambda: app.update_free_throws([2015, 2016]),
        "free throws no stars": lambda: app.update_free_throws([2026, 2026]),
        "radar default": lambda: app.update_radar(app.DEFAULT_PLAYERS),
        "radar empty": lambda: app.update_radar([]),
        "table": lambda: app.update_table(years),
        "table narrow": lambda: app.update_table([2015, 2016]),
        "explorer": lambda: app.update_explorer(years, [0, 1]),
        "explorer none": lambda: app.update_explorer(years, None),
    }
    failed = 0
    for name, run in checks.items():
        try:
            run()
            print("ok    ", name)
        except Exception as exc:  # report every failure, not just the first
            failed += 1
            print("FAIL  ", name, "->", type(exc).__name__, exc)
    print("\n%d of %d passed (%s plotly/dash)" % (len(checks) - failed, len(checks),
                                                  "stand-in" if stubbed else "real"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()

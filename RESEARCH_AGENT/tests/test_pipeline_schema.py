"""
Smoke test for the graph's conditional loop logic — verifies the
routing function without invoking any real LLM/search calls.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pipeline.graph import _loop_or_continue


def test_loop_or_continue_routes_to_researcher_when_not_enough():
    state = {"enough_info": False}
    assert _loop_or_continue(state) == "researcher"


def test_loop_or_continue_routes_to_fact_checker_when_enough():
    state = {"enough_info": True}
    assert _loop_or_continue(state) == "fact_checker"


def test_loop_or_continue_defaults_to_fact_checker_if_missing_key():
    assert _loop_or_continue({}) == "fact_checker"

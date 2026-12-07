"""Tests for the optional Streamlit dashboard's calculation adapter."""

import pytest

from irrigation.gui import load_example_payload, run_complete_plan


def test_dashboard_example_runs_through_existing_complete_plan_engine():
    payload = load_example_payload()
    output = run_complete_plan(payload, language="fr")

    assert output["result"]["sector_design"]
    assert output["report"]["language"] == "fr"
    assert 'lang="fr" dir="ltr"' in output["report"]["html"]
    assert output["report"]["sector_count"] == len(payload["sectors"])


def test_dashboard_rejects_non_object_payload():
    with pytest.raises(ValueError, match="JSON object"):
        run_complete_plan([], language="ar")


@pytest.mark.parametrize("language", ["ar", "fr", "en"])
def test_dashboard_report_adapter_supports_all_report_languages(language):
    output = run_complete_plan(load_example_payload(), language=language)

    assert output["report"]["language"] == language
    assert f'lang="{language}"' in output["report"]["html"]

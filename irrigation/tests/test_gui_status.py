"""Tests for translated hydraulic status messages in the Streamlit GUI."""

import pytest

from irrigation.gui import complete_plan_status_presentation, _LABELS


@pytest.mark.parametrize(
    "status,expected_level,message_key,status_key",
    [
        ("passed", "success", "hydraulic_success", "hydraulic_passed"),
        ("failed", "error", "hydraulic_failed_message", "hydraulic_failed"),
        (
            "partially_assessed",
            "warning",
            "hydraulic_partial_message",
            "hydraulic_partially_assessed",
        ),
        (None, "info", "hydraulic_unknown_message", "hydraulic_not_assessed"),
        ("unknown", "info", "hydraulic_unknown_message", "hydraulic_not_assessed"),
    ],
)
@pytest.mark.parametrize("language", ["ar", "fr", "en"])
def test_complete_plan_status_presentation_uses_matching_severity_and_translation(
    status, expected_level, message_key, status_key, language
):
    level, message, status_label = complete_plan_status_presentation(
        status, _LABELS[language]
    )

    assert level == expected_level
    assert message == _LABELS[language][message_key]
    assert status_label == _LABELS[language][status_key]


def test_failed_and_partial_hydraulic_messages_are_not_success_messages():
    for language in ("ar", "fr", "en"):
        labels = _LABELS[language]
        assert complete_plan_status_presentation("failed", labels)[1] != labels["success"]
        assert complete_plan_status_presentation("partially_assessed", labels)[1] != labels["success"]

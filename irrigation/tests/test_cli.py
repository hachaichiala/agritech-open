from irrigation import __main__ as irrigation_cli


def test_cli_passes_optional_suction_parameters_to_design(monkeypatch):
    suction = {
        "atmospheric_pressure_bar": 1.0,
        "vapor_pressure_bar": 0.03,
        "static_suction_head_m": 2.0,
        "suction_losses_m": 0.5,
    }
    captured = {}

    def fake_design(**kwargs):
        captured.update(kwargs)
        return {"npsh_analysis": {"available_npsh_m": 10.0}}

    monkeypatch.setattr(
        irrigation_cli,
        "design_drip_irrigation_system",
        fake_design,
    )
    result = irrigation_cli._run_design({
        "sector_parameters": {},
        "pressure_range": {
            "minimum_bar": 1.0,
            "maximum_bar": 4.0,
        },
        "upstream_system_parameters": {},
        "pump_data": {},
        "suction_parameters": suction,
    })

    assert captured["suction_parameters"] == suction
    assert result["npsh_analysis"]["available_npsh_m"] == 10.0


def test_flush_cli_returns_flushing_estimate(monkeypatch, capsys):
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "internal_diameter_m": 0.016,
            "lateral_length_m": 50.0,
            "flushing_velocity_m_s": 0.3,
            "number_of_laterals": 2,
            "pipe_volume_exchanges": 2.0,
        },
    )

    assert irrigation_cli.main(["flush", "input.json"]) == 0
    output = capsys.readouterr().out
    assert '"total_flushing_water_volume_l"' in output
    assert '"sequential_runtime_minutes"' in output

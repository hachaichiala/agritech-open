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



def test_crop_water_cli_returns_daily_crop_demand(monkeypatch, capsys):
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "crops": [
                {"name": "trees", "kc": 0.8, "area_m2": 100.0},
            ],
            "et0_mm_day": 5.0,
            "application_efficiency_percent": 80.0,
        },
    )

    assert irrigation_cli.main(["crop-water", "crops.json"]) == 0
    output = capsys.readouterr().out
    assert '"net_crop_water_requirement_l_day": 400.0' in output
    assert '"gross_irrigation_requirement_l_day": 500.0' in output


def test_filter_loss_cli_reports_series_pressure_loss(monkeypatch, capsys):
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "flow_lph": 2000.0,
            "components": [
                {
                    "name": "screen filter",
                    "rated_flow_lph": 3000.0,
                    "reference_head_loss_m": 1.5,
                    "exponent": 2.0,
                },
                {
                    "name": "media filter",
                    "rated_flow_lph": 3000.0,
                    "reference_head_loss_m": 2.0,
                    "exponent": 2.0,
                },
            ],
        },
    )

    assert irrigation_cli.main(["filter-loss", "filters.json"]) == 0
    output = capsys.readouterr().out
    assert '"total_head_loss_m": 1.5555555555555554' in output
    assert '"component_count": 2' in output



def test_crop_plan_cli_builds_sector_water_and_runtime_report(monkeypatch, capsys):
    captured = {}

    def fake_plan(**kwargs):
        captured.update(kwargs)
        return {
            "daily_irrigation_requirements_l": {"trees": 500.0},
            "schedule": {"summary": {"fits_available_runtime": True}},
        }

    monkeypatch.setattr(irrigation_cli, "plan_daily_irrigation_from_crops", fake_plan)
    monkeypatch.setattr(
        irrigation_cli,
        "_load_payload",
        lambda source: {
            "sector_design": {"sectors": [{"name": "trees"}]},
            "crops_by_sector": {"trees": [{"name": "orchard", "kc": 0.8, "area_m2": 100.0}]},
            "et0_mm_day": 5.0,
            "available_runtime_hours_per_day": 8.0,
            "application_efficiency_percent": 80.0,
        },
    )

    assert irrigation_cli.main(["crop-plan", "plan.json"]) == 0
    assert captured["et0_mm_day"] == 5.0
    output = capsys.readouterr().out
    assert '"daily_irrigation_requirements_l"' in output
    assert '"fits_available_runtime": true' in output

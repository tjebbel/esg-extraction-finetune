"""The rule-based baseline, the error analysis, the learning-rate sweep helpers and the pipeline runner."""

import json

import pytest
import yaml

from extract import evaluate, pipeline, sweep
from extract.baseline import _value, extract, reporting_year


@pytest.mark.parametrize(
    "raw, dutch, expected",
    [
        ("182,400", False, 182400), ("14.2", False, 14.2), ("1 234", False, 1234), ("1,234.5", False, 1234.5),
        ("245.600", True, 245600), ("27,5", True, 27.5), ("1.234,5", True, 1234.5), ("14.300", True, 14300),
    ],
)
def test_number_formats(raw, dutch, expected):
    assert _value(raw, None, dutch) == expected


def test_english_email():
    text = ("Hi Tjebbe,\n\nAs requested the figures for 2025: our electricity bill shows 182,400 kWh, gas was 23,150 m3. "
            "The two delivery vans used 8,920 litres of diesel. We now have 17 people on the payroll (14.2 FTE). "
            "Total invoice amount for energy: EUR 61,280.40.\n\nBest,\nSanne")
    got = extract(text)
    assert got["reporting_year"] == 2025 and got["electricity_kwh"] == 182400 and got["natural_gas_m3"] == 23150
    assert got["diesel_litres"] == 8920 and got["employees_headcount"] == 17 and got["employees_fte"] == 14.2
    assert got["water_m3"] is None  # nothing invented from the invoice amount


def test_dutch_email_with_subset_and_kg():
    text = ("Beste Tjebbe,\n\nHierbij de gegevens over 2025. Stroomverbruik: 245.600 kWh, waarvan 61.000 kWh van onze eigen "
            "zonnepanelen. Gas: 18.420 m³. We hebben 32 medewerkers (27,5 fte). Het afval kwam uit op 14.300 kg.\n\nGroet,\nPeter")
    got = extract(text)
    assert got["electricity_kwh"] == 245600 and got["renewable_electricity_kwh"] == 61000
    assert got["natural_gas_m3"] == 18420 and got["employees_headcount"] == 32 and got["employees_fte"] == 27.5
    assert got["waste_tonnes"] == 14.3


def test_other_years_and_mwh():
    text = "Overview of 2024. We used 1.2 MWh of electricity. In 2023 it was 1.5 MWh. Heating gas came to 3,320 cubic metres."
    got = extract(text)
    assert got["electricity_kwh"] == 1200 and got["natural_gas_m3"] == 3320
    assert reporting_year("Jaar: 2024\nElektriciteit: 22.290 kWh") == 2024
    assert extract("Jaar: 2024\nElektriciteit: 22.290 kWh")["electricity_kwh"] == 22290


def test_error_analysis_counts_kinds(tmp_path):
    rows = [
        {"text": "a", "answer": {"electricity_kwh": 1000.0}, "output": json.dumps({"electricity_kwh": 1.0})},
        {"text": "b", "answer": {"water_m3": 5.0}, "output": json.dumps({"water_m3": None, "diesel_litres": 3.0})},
        {"text": "c", "answer": {}, "output": "not json"},
    ]
    keys = __import__("extract.schema", fromlist=["KEYS"]).KEYS
    for row in rows[:2]:
        parsed = json.loads(row["output"])
        row["output"] = json.dumps({k: parsed.get(k) for k in keys})
    (tmp_path / "predictions_x_synthetic.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    report = evaluate.error_analysis("x", tmp_path)
    assert "| electricity_kwh | 0 | 0 | 0 | 1 |" in report  # off by a factor 1,000
    assert "| water_m3 | 1 | 0 | 0 | 0 |" in report and "| diesel_litres | 0 | 1 | 0 | 0 |" in report
    assert "| invalid JSON | 1 |" in report and (tmp_path / "errors_x.md").exists()


def test_sweep_helpers(tmp_path):
    log = "Iter 1: Val loss 2.311, Val took 1.2s\nIter 100: Train loss 0.9\nIter 100: Val loss 0.412, Val took 1.1s"
    assert sweep.val_losses(log) == [(1, 2.311), (100, 0.412)]
    base = yaml.safe_load(sweep.CONFIG.read_text())
    config = sweep.sweep_config(base, 5e-5, 300, tmp_path)
    assert config["learning_rate"] == 5e-5 and config["iters"] == 300 and config["adapter_path"].endswith("lr_5e-05")
    assert config["lora_parameters"] == base["lora_parameters"]
    text = sweep.report([(1e-5, 0.6), (5e-5, 0.41), (1e-4, None)], 300)
    assert "| 5e-05 (best) | 0.410 |" in text and "| 0.0001 | failed |" in text


def test_lora_config_follows_the_research_defaults():
    config = yaml.safe_load(sweep.CONFIG.read_text())
    assert config["num_layers"] == -1  # every block
    assert {"mlp.gate_proj", "mlp.up_proj", "mlp.down_proj"} <= set(config["lora_parameters"]["keys"])  # MLP too
    assert config["mask_prompt"] is True


def test_pipeline_lists_steps_and_skips_mlx_off_apple_silicon(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["pipeline", "--list"])
    assert pipeline.main() == 0
    assert "train" in capsys.readouterr().out
    monkeypatch.setattr(pipeline, "mlx_available", lambda: False)
    monkeypatch.setattr("sys.argv", ["pipeline", "train"])
    assert pipeline.main() == 0
    assert "skip train" in capsys.readouterr().err


def test_sweep_stops_with_a_clear_message_when_the_data_is_missing(tmp_path, monkeypatch, capsys):
    from extract import sweep

    config = tmp_path / "lora.yaml"
    config.write_text("data: data/processed\n")
    monkeypatch.setattr(sweep, "ROOT", tmp_path)
    monkeypatch.setattr(sweep, "CONFIG", config)
    monkeypatch.setattr("sys.argv", ["sweep"])
    assert sweep.main() == 2
    assert "extract.pipeline data rules" in capsys.readouterr().err


def test_sweep_reads_validation_loss_from_old_and_new_mlx_lm_output():
    from extract.sweep import val_losses

    old = "Iter 100: Val loss 1.512, Val took 3.1s\nIter 300: Val loss 0.402, Val took 3.0s\n"
    new = "   100    1.498 ▼    512 tok/s\n   100    val 1.512    3.10s\n   300    val 0.402    3.02s\n  save  0000300_adapters.safetensors\n"
    assert val_losses(old) == [(100, 1.512), (300, 0.402)]
    assert val_losses(new) == [(100, 1.512), (300, 0.402)]


def test_sweep_reads_validation_loss_through_terminal_colour_codes():
    from extract.sweep import val_losses

    coloured = "  \x1b[38;5;244m 100\x1b[0m    \x1b[1;35mval\x1b[0m \x1b[1m0.063\x1b[0m    \x1b[38;5;244m32.76s\x1b[0m\n  \x1b[38;5;244m 300\x1b[0m    \x1b[1;35mval\x1b[0m \x1b[1m0.012\x1b[0m    \x1b[38;5;244m33.46s\x1b[0m\n"
    assert val_losses(coloured) == [(100, 0.063), (300, 0.012)]

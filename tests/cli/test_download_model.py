from unittest.mock import patch

from cli.steps import download_model


def test_run_loads_laya_model_and_returns_config():
    config = {"existing": True}

    with patch("laya.load") as mock_load:
        result = download_model.run(config)

    mock_load.assert_called_once_with()
    assert result is config

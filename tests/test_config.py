"""Tests for config loading and validation."""
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "whisper_ptt"))

from config import (
    AgentConfig,
    AppConfig,
    AudioConfig,
    InjectionConfig,
    ModelConfig,
    StartupConfig,
    _validate,
    load_config,
)


def test_load_config_defaults(tmp_path):
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text("hotkey: 'alt+w'\n", encoding="utf-8")

    import config as cfg_module
    original = cfg_module.CONFIG_PATH
    cfg_module.CONFIG_PATH = cfg_file
    try:
        cfg = load_config()
    finally:
        cfg_module.CONFIG_PATH = original

    assert cfg.hotkey == "alt+w"
    assert cfg.model.size == "small"
    assert cfg.audio.samplerate == 16000
    assert cfg.injection.method == "clipboard"
    assert cfg.log_level == "INFO"


def test_load_config_missing_file(tmp_path):
    import config as cfg_module
    original = cfg_module.CONFIG_PATH
    cfg_module.CONFIG_PATH = tmp_path / "nonexistent.yaml"
    try:
        with pytest.raises(FileNotFoundError):
            load_config()
    finally:
        cfg_module.CONFIG_PATH = original


def test_validate_invalid_model_size():
    cfg = AppConfig(model=ModelConfig(size="giant"))
    with pytest.raises(ValueError, match="model.size"):
        _validate(cfg)


def test_validate_invalid_device():
    cfg = AppConfig(model=ModelConfig(device="tpu"))
    with pytest.raises(ValueError, match="model.device"):
        _validate(cfg)


def test_validate_invalid_compute_type():
    cfg = AppConfig(model=ModelConfig(compute_type="bfloat16"))
    with pytest.raises(ValueError, match="model.compute_type"):
        _validate(cfg)


def test_validate_negative_samplerate():
    cfg = AppConfig(audio=AudioConfig(samplerate=-1))
    with pytest.raises(ValueError, match="samplerate"):
        _validate(cfg)


def test_validate_invalid_channels():
    cfg = AppConfig(audio=AudioConfig(channels=3))
    with pytest.raises(ValueError, match="channels"):
        _validate(cfg)


def test_validate_invalid_injection_method():
    cfg = AppConfig(injection=InjectionConfig(method="mouse_click"))
    with pytest.raises(ValueError, match="injection.method"):
        _validate(cfg)


def test_validate_empty_hotkey():
    cfg = AppConfig(hotkey="   ")
    with pytest.raises(ValueError, match="hotkey"):
        _validate(cfg)


def test_validate_invalid_log_level():
    cfg = AppConfig(log_level="VERBOSE")
    with pytest.raises(ValueError, match="log_level"):
        _validate(cfg)


def test_validate_negative_ollama_timeout():
    cfg = AppConfig(agent=AgentConfig(ollama_timeout_seconds=0))
    with pytest.raises(ValueError, match="ollama_timeout_seconds"):
        _validate(cfg)


def test_validate_valid_config_passes():
    cfg = AppConfig()
    _validate(cfg)  # should not raise

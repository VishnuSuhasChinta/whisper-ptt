from dataclasses import dataclass, field
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).parent / "config.yaml"

_VALID_MODEL_SIZES = {"tiny", "tiny.en", "base", "base.en", "small", "small.en", "medium", "medium.en", "large-v1", "large-v2", "large-v3"}
_VALID_DEVICES = {"cuda", "cpu", "auto"}
_VALID_COMPUTE_TYPES = {"float16", "float32", "int8", "int8_float16", "int16"}
_VALID_INJECTION_METHODS = {"clipboard", "keyboard_write"}
_VALID_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


@dataclass
class ModelConfig:
    size: str = "small"
    device: str = "cuda"
    compute_type: str = "float16"
    language: str = "en"


@dataclass
class AudioConfig:
    samplerate: int = 16000
    channels: int = 1
    max_duration_seconds: int = 60


@dataclass
class InjectionConfig:
    method: str = "clipboard"
    clipboard_restore_delay_ms: int = 50


@dataclass
class StartupConfig:
    add_to_windows_startup: bool = False


@dataclass
class AgentConfig:
    enabled: bool = True
    ollama_url: str = "http://localhost:11434"
    model: str = "llama3.2:3b"
    agent_hotkey: str = "alt+e"
    knowledge_base_dir: str = "knowledge_base"
    ollama_timeout_seconds: int = 15


@dataclass
class AppConfig:
    hotkey: str = "alt+w"
    model: ModelConfig = field(default_factory=ModelConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    injection: InjectionConfig = field(default_factory=InjectionConfig)
    startup: StartupConfig = field(default_factory=StartupConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    log_level: str = "INFO"


def _validate(cfg: AppConfig) -> None:
    errors: list[str] = []

    if cfg.model.size not in _VALID_MODEL_SIZES:
        errors.append(f"model.size '{cfg.model.size}' is invalid. Choose from: {sorted(_VALID_MODEL_SIZES)}")

    if cfg.model.device not in _VALID_DEVICES:
        errors.append(f"model.device '{cfg.model.device}' is invalid. Choose from: {sorted(_VALID_DEVICES)}")

    if cfg.model.compute_type not in _VALID_COMPUTE_TYPES:
        errors.append(f"model.compute_type '{cfg.model.compute_type}' is invalid. Choose from: {sorted(_VALID_COMPUTE_TYPES)}")

    if cfg.audio.samplerate <= 0:
        errors.append(f"audio.samplerate must be positive, got {cfg.audio.samplerate}")

    if cfg.audio.channels not in (1, 2):
        errors.append(f"audio.channels must be 1 or 2, got {cfg.audio.channels}")

    if cfg.audio.max_duration_seconds <= 0:
        errors.append(f"audio.max_duration_seconds must be positive, got {cfg.audio.max_duration_seconds}")

    if cfg.injection.method not in _VALID_INJECTION_METHODS:
        errors.append(f"injection.method '{cfg.injection.method}' is invalid. Choose from: {sorted(_VALID_INJECTION_METHODS)}")

    if cfg.injection.clipboard_restore_delay_ms < 0:
        errors.append(f"injection.clipboard_restore_delay_ms must be >= 0, got {cfg.injection.clipboard_restore_delay_ms}")

    if not cfg.hotkey.strip():
        errors.append("hotkey cannot be empty")

    if cfg.agent.enabled and not cfg.agent.agent_hotkey.strip():
        errors.append("agent.agent_hotkey cannot be empty when agent is enabled")

    if cfg.agent.ollama_timeout_seconds <= 0:
        errors.append(f"agent.ollama_timeout_seconds must be positive, got {cfg.agent.ollama_timeout_seconds}")

    if cfg.log_level not in _VALID_LOG_LEVELS:
        errors.append(f"log_level '{cfg.log_level}' is invalid. Choose from: {sorted(_VALID_LOG_LEVELS)}")

    if errors:
        msg = "Invalid config.yaml:\n" + "\n".join(f"  - {e}" for e in errors)
        raise ValueError(msg)


def load_config() -> AppConfig:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"Config file not found: {CONFIG_PATH}")
    with open(CONFIG_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if data is None:
        data = {}
    cfg = AppConfig(
        hotkey=data.get("hotkey", "alt+w"),
        model=ModelConfig(**data.get("model", {})),
        audio=AudioConfig(**data.get("audio", {})),
        injection=InjectionConfig(**data.get("injection", {})),
        startup=StartupConfig(**data.get("startup", {})),
        agent=AgentConfig(**data.get("agent", {})),
        log_level=data.get("log_level", "INFO"),
    )
    _validate(cfg)
    return cfg

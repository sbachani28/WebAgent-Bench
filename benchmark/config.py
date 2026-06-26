"""Shared configuration for all benchmark modules."""
import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class BenchmarkConfig:
    # LLM backend — override with env vars
    llm_provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", "openai"))
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "gpt-4o"))
    openai_api_key: Optional[str] = field(default_factory=lambda: os.getenv("OPENAI_API_KEY"))
    anthropic_api_key: Optional[str] = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY"))

    # Browser settings
    headless: bool = field(default_factory=lambda: os.getenv("HEADLESS", "true").lower() == "true")
    browser_timeout_ms: int = 30_000

    # Mock server
    mock_server_host: str = "127.0.0.1"
    mock_server_port: int = 8765

    # Repetitions per scenario (increase for statistical significance)
    trials_per_scenario: int = field(default_factory=lambda: int(os.getenv("TRIALS", "3")))

    # Results directory
    results_dir: str = field(default_factory=lambda: os.getenv("RESULTS_DIR", "results"))

    @property
    def mock_server_base_url(self) -> str:
        return f"http://{self.mock_server_host}:{self.mock_server_port}"

    def get_llm(self):
        """Return an LLM instance for use with browser-use 0.13+."""
        if self.llm_provider == "anthropic":
            from browser_use.llm import ChatAnthropic
            return ChatAnthropic(
                model=self.llm_model or "claude-opus-4-8",
                api_key=self.anthropic_api_key,
            )
        else:
            from browser_use.llm import ChatOpenAI
            return ChatOpenAI(
                model=self.llm_model,
                api_key=self.openai_api_key,
            )


DEFAULT_CONFIG = BenchmarkConfig()

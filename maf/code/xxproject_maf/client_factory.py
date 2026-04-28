"""Model client factory for XXProject MAF agents.



Priority order:

1. DeepSeek via OpenAI-compatible Chat Completions API.

2. OpenAI via Chat Completions API.



The O3DE Editor-side MCP server is separate and runs inside O3DE Python 3.10.

This factory is for the external MAF runtime, currently Python 3.13.

"""

from __future__ import annotations



import os

import sys

from dataclasses import dataclass

from pathlib import Path

from typing import Any



from .env_loader import load_env_files



AGENT_FRAMEWORK_ROOT = Path(os.environ.get("AGENT_FRAMEWORK_ROOT", "G:/AXX/O3DE/agent-framework"))

AGENT_FRAMEWORK_PYTHON = AGENT_FRAMEWORK_ROOT / "python"

AGENT_FRAMEWORK_PACKAGES = AGENT_FRAMEWORK_PYTHON / "packages"





def ensure_agent_framework_source_path() -> None:

    """Allow running from the checked-out MAF source tree before pip install."""



    package_dirs = (

        AGENT_FRAMEWORK_PACKAGES / "core",

        AGENT_FRAMEWORK_PACKAGES / "openai",

    )

    for package_dir in package_dirs:

        if package_dir.exists():

            value = str(package_dir)

            if value not in sys.path:

                sys.path.insert(0, value)





@dataclass(frozen=True)

class ModelClientConfig:

    provider: str

    model: str

    api_key_env: str

    base_url: str | None

    client_kind: str = "openai_chat_completion"



    def public_summary(self) -> dict[str, str | None]:

        return {

            "provider": self.provider,

            "model": self.model,

            "api_key_env": self.api_key_env,

            "base_url": self.base_url,

            "client_kind": self.client_kind,

        }





def resolve_model_config(env_file: str | Path | None = None) -> ModelClientConfig:

    load_env_files(env_file)



    deepseek_key = os.environ.get("DEEPSEEK_API_KEY")

    if deepseek_key:

        return ModelClientConfig(

            provider="deepseek",

            model=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),

            api_key_env="DEEPSEEK_API_KEY",

            base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),

        )



    openai_key = os.environ.get("OPENAI_API_KEY")

    if openai_key:

        return ModelClientConfig(

            provider="openai",

            model=os.environ.get("OPENAI_CHAT_COMPLETION_MODEL") or os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),

            api_key_env="OPENAI_API_KEY",

            base_url=os.environ.get("OPENAI_BASE_URL"),

        )



    raise RuntimeError(

        "No model API key found. Set DEEPSEEK_API_KEY first, or set OPENAI_API_KEY as fallback. "

        "You can place it in maf/code/.env, maf/.env, project .env, or the process environment."

    )





def create_chat_client(env_file: str | Path | None = None) -> tuple[Any, ModelClientConfig]:

    """Create the MAF chat client, preferring DeepSeek."""



    ensure_agent_framework_source_path()

    config = resolve_model_config(env_file)



    try:

        from agent_framework.openai import OpenAIChatCompletionClient

    except ModuleNotFoundError as exc:

        raise RuntimeError(

            "MAF OpenAI integration is not importable. Install agent-framework-openai, "

            "or run from the checked-out agent-framework source with dependencies installed."

        ) from exc



    api_key = os.environ[config.api_key_env]

    client = OpenAIChatCompletionClient(

        model=config.model,

        api_key=api_key,

        base_url=config.base_url,

    )

    return client, config
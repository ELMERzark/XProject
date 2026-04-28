"""Runtime helpers for interactive MAF model-agent conversations."""

from __future__ import annotations



import asyncio

from pathlib import Path

from typing import Any



from .agent_catalog import get_agent_spec

from .client_factory import create_chat_client, ensure_agent_framework_source_path, resolve_model_config





def create_model_agent(agent_name: str = "ProducerAgent", *, env_file: str | Path | None = None) -> tuple[Any, dict[str, str | None]]:

    ensure_agent_framework_source_path()

    client, config = create_chat_client(env_file)

    spec = get_agent_spec(agent_name)



    try:

        from agent_framework import Agent

    except ModuleNotFoundError as exc:

        raise RuntimeError(

            "MAF core is not importable. Install agent-framework-core, or ensure the local "

            "agent-framework source checkout is available."

        ) from exc



    agent = Agent(

        client=client,

        name=spec.name,

        description=spec.role,

        instructions=spec.instruction_block(),

    )

    return agent, config.public_summary()





async def run_single_turn(prompt: str, *, agent_name: str = "ProducerAgent", env_file: str | Path | None = None) -> str:

    agent, _config = create_model_agent(agent_name, env_file=env_file)

    response = await agent.run(prompt)

    return getattr(response, "text", str(response))





def run_single_turn_sync(prompt: str, *, agent_name: str = "ProducerAgent", env_file: str | Path | None = None) -> str:

    return asyncio.run(run_single_turn(prompt, agent_name=agent_name, env_file=env_file))





def check_model_config(env_file: str | Path | None = None) -> dict[str, str | None]:

    config = resolve_model_config(env_file)

    return config.public_summary()
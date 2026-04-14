"""
Model factory for creating LLM model instances.
Uses the Anthropic API exclusively through the Strands SDK.
"""

import os

from strands.models.anthropic import AnthropicModel


DEFAULT_SUPERVISOR_MODEL = "claude-sonnet-4-5"
DEFAULT_WORKER_MODEL = "claude-haiku-4-5"
DEFAULT_MAX_TOKENS = 8192


def _resolve_api_key(explicit_key: str = None) -> str:
    api_key = explicit_key or os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError(
            "ANTHROPIC_API_KEY is not set. Export it in your environment or add it to .env."
        )
    return api_key


def create_model(
    model_id: str = None,
    api_key: str = None,
    max_tokens: int = None,
    temperature: float = None,
) -> AnthropicModel:
    """
    Create an Anthropic Claude model instance.

    Args:
        model_id: Anthropic model ID (e.g., 'claude-sonnet-4-5').
        api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var).
        max_tokens: Max tokens to generate.
        temperature: Sampling temperature.

    Returns:
        AnthropicModel instance configured for the specified model.
    """
    final_model_id = model_id or os.getenv("ANTHROPIC_MODEL_ID", DEFAULT_SUPERVISOR_MODEL)
    final_max_tokens = max_tokens or int(os.getenv("ANTHROPIC_MAX_TOKENS", str(DEFAULT_MAX_TOKENS)))
    resolved_key = _resolve_api_key(api_key)

    params = {}
    if temperature is not None:
        params["temperature"] = temperature

    print(f"[model_factory] Creating Anthropic model: {final_model_id}")

    return AnthropicModel(
        client_args={"api_key": resolved_key},
        model_id=final_model_id,
        max_tokens=final_max_tokens,
        params=params or None,
    )


def create_supervisor_model(config) -> AnthropicModel:
    """
    Create Anthropic model for the supervisor agent (Claude Sonnet).

    Args:
        config: Config object with anthropic_model_id and anthropic_api_key.

    Returns:
        AnthropicModel instance for supervisor.
    """
    return create_model(
        model_id=config.anthropic_model_id,
        api_key=config.anthropic_api_key,
        max_tokens=config.anthropic_max_tokens,
    )


def create_worker_model(config) -> AnthropicModel:
    """
    Create Anthropic model for worker agents (Claude Haiku).

    Args:
        config: Config object with anthropic_worker_model_id and anthropic_api_key.

    Returns:
        AnthropicModel instance for worker.
    """
    return create_model(
        model_id=config.anthropic_worker_model_id,
        api_key=config.anthropic_api_key,
        max_tokens=config.anthropic_max_tokens,
    )

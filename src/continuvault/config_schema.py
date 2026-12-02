"""Declarative Hermes UI schema for ContinuVault's non-secret capture policy."""

from plugins.memory.config_schema import (
    KIND_SELECT,
    STORAGE_FLAT_JSON,
    ProviderConfigSchema,
    ProviderField,
    ProviderFieldOption,
)

CONFIG_SCHEMA = ProviderConfigSchema(
    name="continuvault",
    label="ContinuVault",
    storage=STORAGE_FLAT_JSON,
    fields=(
        ProviderField(
            key="capture_policy",
            label="Automatic capture policy",
            kind=KIND_SELECT,
            default="explicit",
            description="Keep explicit memory requests as the default.",
            options=(
                ProviderFieldOption(
                    value="explicit",
                    label="Explicit requests only",
                    description="Capture user turns that begin with Remember:.",
                ),
                ProviderFieldOption(
                    value="all_primary_turns",
                    label="All primary user turns",
                    description=(
                        "Opt in to storing eligible primary-context user turns as untrusted."
                    ),
                ),
            ),
        ),
    ),
)

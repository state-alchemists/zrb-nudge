"""The zrb units this package needs, resolved across the layouts zrb has shipped."""

try:
    from zrb.llm.capabilities.tool_call import auto_approve
    from zrb.llm.presentation.ui.trigger import TriggerInput
except ImportError:
    from zrb.llm.tool_call import auto_approve
    from zrb.llm.ui.trigger import TriggerInput

try:
    from zrb.llm.contracts.shared.input_source import InputProvenance
except ImportError:
    try:
        from zrb.llm.shared.input_source import InputProvenance
    except ImportError:
        from zrb.llm.input_source import InputProvenance

__all__ = ["InputProvenance", "TriggerInput", "auto_approve"]

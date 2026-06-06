"""Galaxy mass models: baryonic-only (Stage 2), NFW, Burkert, MOND/RAR (later)."""

__all__ = ["main", "run_baryonic_only"]


def __getattr__(name: str):
    if name in __all__:
        from src.models import baryonic_only

        return getattr(baryonic_only, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

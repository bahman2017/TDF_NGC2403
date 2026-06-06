"""Public data ingestion for NGC 2403 (Stage 1)."""

__all__ = ["main", "run_ingestion"]


def __getattr__(name: str):
    if name in __all__:
        from src.data_ingestion import ngc2403_ingest

        return getattr(ngc2403_ingest, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

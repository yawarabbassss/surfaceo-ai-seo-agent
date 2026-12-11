"""Fix mode: audit -> fix plan (JSON the LLM fills in) -> apply (dry-run by default) -> rollback."""
from .plan import build_plan, load_plan, save_plan, validate_plan  # noqa: F401

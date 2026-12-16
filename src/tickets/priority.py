"""Priority validation for synthetic CeylonTech tickets."""

VALID_PRIORITIES = frozenset({"P1", "P2", "P3", "P4"})


def validate_priority(priority: str) -> str:
    """Validate an explicitly supplied ticket priority."""

    if not isinstance(priority, str):
        raise ValueError("Priority must be a string.")

    if priority not in VALID_PRIORITIES:
        raise ValueError(
            "Invalid priority. Expected one of: P1, P2, P3, P4."
        )

    return priority

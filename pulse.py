"""Pure timing helpers for animations cancelled on Stop, Reset, and close.

With the default six pips, the held cycle lasts count + 1 seconds (7 s):

    step 0 -> [T, F, F, F, F, F]
    step 1 -> [T, T, F, F, F, F]
    step 2 -> [T, T, T, F, F, F]
    step 3 -> [T, T, T, T, F, F]
    step 4 -> [T, T, T, T, T, F]
    step 5 -> [T, T, T, T, T, T]
    step 6 -> [T, T, T, T, T, T]  (hold)
    step 7 -> same as step 0

The value flash remains at 2 Hz, deliberately below the 3 Hz photosensitivity
threshold.
"""

PIP_COUNT = 6
PIP_STEP_MS = 1000
FLASH_MS = 500


def pip_states(
    step: int,
    count: int = PIP_COUNT,
    hold_full: bool = True,
) -> list[bool]:
    """Return cumulative pip states for a step, optionally holding full."""
    if count <= 0:
        return []
    cycle = count + 1 if hold_full else count
    step_in_cycle = max(0, int(step)) % cycle
    if hold_full and step_in_cycle == count:
        return [True] * count
    return [index <= step_in_cycle for index in range(count)]


def next_flash_state(current: bool) -> bool:
    """Toggle the value flash between its on and off styles."""
    return not current

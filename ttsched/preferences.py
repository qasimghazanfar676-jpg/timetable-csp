import math

from ttsched.constraints import DEFAULT_WEIGHTS


def normalize_weights(weights=None):

    result = DEFAULT_WEIGHTS.copy()

    if weights is not None:

        unknown = set(weights) - set(result)

        if unknown:
            raise ValueError(
                f"Unknown preference weights: {sorted(unknown)}"
            )

        result.update(weights)

    for key, value in result.items():

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError(
                f"Invalid weight for {key}: {value}"
            )

        result[key] = float(value)

    return result
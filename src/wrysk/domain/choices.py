from collections.abc import Mapping, Sequence

import numpy as np
from numpy.typing import NDArray

from wrysk.domain.economics import Action, Column

type Actions = NDArray[np.str_]


def always(action: Action, count: int) -> Actions:
    return np.full(count, action.value)


def best_actions(
    contributions: Mapping[Action, Column], tie_break_order: Sequence[Action]
) -> Actions:
    ranked = np.stack([contributions[action] for action in tie_break_order])
    return np.array(tie_break_order)[ranked.argmax(axis=0)]


def of_chosen(actions: Actions, by_action: Mapping[Action, Column | float]) -> Column:
    return np.select([actions == action for action in by_action], list(by_action.values()))


def distribution(actions: Actions) -> dict[Action, int]:
    return {action: int((actions == action).sum()) for action in Action}

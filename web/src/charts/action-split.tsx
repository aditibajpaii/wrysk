import type { ByActionInt } from "../api";
import { percent } from "../format";
import { ACTION_FILL, ACTIONS } from "../ui/action-label";
import { ACTION } from "../wording";

export function ActionSplit({ actions }: { actions: ByActionInt }) {
  const total = ACTIONS.reduce((sum, action) => sum + actions[action], 0);
  const shares = ACTIONS.map((action) => `${ACTION[action]} ${percent(actions[action] / total)}`);
  return (
    <div
      role="img"
      aria-label={shares.join(", ")}
      title={shares.join("\n")}
      className="flex h-2 min-w-32 gap-0.5 overflow-hidden rounded-full"
    >
      {ACTIONS.filter((action) => actions[action] > 0).map((action) => (
        <span key={action} className={ACTION_FILL[action]} style={{ flexGrow: actions[action] }} />
      ))}
    </div>
  );
}

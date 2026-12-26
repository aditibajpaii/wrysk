import { Action } from "../api";
import { ACTION } from "../wording";

export const ACTIONS = Object.values(Action);

export const ACTION_FILL: Record<Action, string> = {
  COD: "bg-cod",
  OTP: "bg-otp",
  PREPAID: "bg-prepaid",
};

export function ActionLabel({ action }: { action: Action }) {
  return (
    <span className="whitespace-nowrap">
      <span
        className={`mr-2 inline-block size-2 rounded-full align-middle ${ACTION_FILL[action]}`}
        aria-hidden
      />
      {ACTION[action]}
    </span>
  );
}

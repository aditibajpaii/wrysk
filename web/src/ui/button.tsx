import type { ComponentProps } from "react";
import { Link } from "react-router";

const SHAPE =
  "inline-flex shrink-0 items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors disabled:opacity-50";
const WHEN_CHOSEN =
  "aria-pressed:border-accent aria-pressed:text-accent aria-[current]:border-accent aria-[current]:text-accent";
const LOOK = {
  primary: `${SHAPE} bg-accent text-canvas hover:bg-accent/85`,
  quiet: `${SHAPE} ${WHEN_CHOSEN} border border-line text-ink hover:bg-raised`,
};

type ButtonProps = ComponentProps<"button"> & { look?: keyof typeof LOOK };

export function Button({ look = "quiet", ...props }: ButtonProps) {
  return <button type="button" className={LOOK[look]} {...props} />;
}

export function ButtonLink(props: ComponentProps<typeof Link>) {
  return <Link className={LOOK.quiet} {...props} />;
}

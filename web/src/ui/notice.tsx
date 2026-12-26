import { CircleAlert, Info } from "lucide-react";
import type { ReactNode } from "react";

const TONE = {
  info: { Icon: Info, color: "text-accent", role: "note" },
  error: { Icon: CircleAlert, color: "text-bad", role: "alert" },
};

type NoticeProps = { tone: keyof typeof TONE; title: string; children?: ReactNode };

export function Notice({ tone, title, children }: NoticeProps) {
  const { Icon, color, role } = TONE[tone];
  return (
    <div role={role} className="flex gap-3 rounded-lg border border-line bg-raised p-4 text-sm">
      <Icon className={`size-5 shrink-0 ${color}`} aria-hidden />
      <div className="space-y-1">
        <p className="font-medium">{title}</p>
        {children && <div className="text-muted text-pretty">{children}</div>}
      </div>
    </div>
  );
}

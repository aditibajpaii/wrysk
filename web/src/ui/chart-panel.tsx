import { ChartNoAxesColumn, Table } from "lucide-react";
import { type ReactNode, useState } from "react";
import { Button } from "./button";
import { Panel } from "./panel";

type ChartPanelProps = { title: string; note: ReactNode; table: ReactNode; children: ReactNode };

export function ChartPanel({ title, note, table, children }: ChartPanelProps) {
  const [showsTable, setShowsTable] = useState(false);
  const Icon = showsTable ? ChartNoAxesColumn : Table;
  return (
    <Panel
      title={title}
      note={note}
      aside={
        <Button onClick={() => setShowsTable(!showsTable)}>
          <Icon className="size-4" aria-hidden />
          {showsTable ? "Chart" : "Table"}
        </Button>
      }
    >
      {showsTable ? table : children}
    </Panel>
  );
}

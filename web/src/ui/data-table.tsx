import type { ReactNode } from "react";

export type Column<Row> = {
  header: string;
  cell: (row: Row) => ReactNode;
  numeric?: boolean;
};

type DataTableProps<Row> = {
  label: string;
  columns: Column<Row>[];
  rows: Row[];
  keyOf: (row: Row) => string | number;
  isMarked?: (row: Row) => boolean;
};

const align = <Row,>({ numeric }: Column<Row>) =>
  numeric ? "text-right tabular-nums" : "text-left";

export function DataTable<Row>({ label, columns, rows, keyOf, isMarked }: DataTableProps<Row>) {
  return (
    <div className="-mx-3 overflow-x-auto">
      <table aria-label={label} className="w-full text-sm">
        <thead className="text-muted">
          <tr>
            {columns.map((column) => (
              <th
                key={column.header}
                scope="col"
                className={`px-3 py-2 font-normal ${align(column)}`}
              >
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={keyOf(row)}
              className={`border-t border-line ${isMarked?.(row) ? "font-medium text-accent" : ""}`}
            >
              {columns.map((column) => (
                <td key={column.header} className={`px-3 py-2 ${align(column)}`}>
                  {column.cell(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

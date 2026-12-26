import { defineConfig } from "@hey-api/openapi-ts";

const READS_SENT_AS_POST = ["decide", "get_break_even_curve"];

export default defineConfig({
  input: "openapi.json",
  output: "src/api",
  parser: {
    hooks: {
      operations: {
        getKind: ({ operationId }) =>
          operationId && READS_SENT_AS_POST.includes(operationId) ? ["query"] : undefined,
      },
    },
  },
  plugins: [
    { name: "@hey-api/typescript", enums: "javascript" },
    { name: "@hey-api/client-fetch", baseUrl: false },
    { name: "@tanstack/react-query", infiniteQueryOptions: false },
  ],
});

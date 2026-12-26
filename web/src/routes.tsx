import type { QueryClientConfig } from "@tanstack/react-query";
import type { RouteObject } from "react-router";
import { Layout, Loading } from "./ui/layout";
import { NotFound, Problem } from "./ui/problem";

export const QUERY_DEFAULTS: QueryClientConfig = {
  defaultOptions: { queries: { staleTime: Number.POSITIVE_INFINITY, retry: false } },
};

export const createRoutes = (): RouteObject[] => [
  {
    element: <Layout />,
    children: [
      {
        errorElement: <Problem />,
        hydrateFallbackElement: <Loading />,
        children: [
          {
            index: true,
            lazy: { Component: async () => (await import("./results/results-page")).ResultsPage },
          },
          {
            path: "economics",
            lazy: {
              Component: async () => (await import("./economics/economics-page")).EconomicsPage,
            },
          },
          {
            path: "orders",
            lazy: { Component: async () => (await import("./orders/orders-page")).OrdersPage },
          },
          {
            path: "orders/:orderId",
            lazy: { Component: async () => (await import("./orders/order-page")).OrderPage },
          },
          {
            path: "agent",
            lazy: { Component: async () => (await import("./agent/agent-page")).AgentPage },
          },
          { path: "*", element: <NotFound /> },
        ],
      },
    ],
  },
];

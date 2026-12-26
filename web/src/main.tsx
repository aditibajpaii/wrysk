import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter } from "react-router";
import { RouterProvider } from "react-router/dom";
import { createRoutes, QUERY_DEFAULTS } from "./routes";
import "./theme.css";

const root = document.getElementById("root");
if (!root) {
  throw new Error("index.html has no #root element");
}

createRoot(root).render(
  <StrictMode>
    <QueryClientProvider client={new QueryClient(QUERY_DEFAULTS)}>
      <RouterProvider router={createBrowserRouter(createRoutes())} />
    </QueryClientProvider>
  </StrictMode>,
);

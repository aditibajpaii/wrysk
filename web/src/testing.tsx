import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, configure, render } from "@testing-library/react";
import { createMemoryRouter } from "react-router";
import { RouterProvider } from "react-router/dom";
import { afterEach, vi } from "vitest";
import { client } from "./api/client.gen";
import { createRoutes, QUERY_DEFAULTS } from "./routes";

configure({ asyncUtilTimeout: 10_000 });
afterEach(cleanup);

export function openPage(path: string, answers: Record<string, Response>) {
  const requests: Request[] = [];
  vi.stubGlobal("scrollTo", vi.fn());
  client.setConfig({
    baseUrl: "http://localhost",
    fetch: async (input, init) => {
      const request = new Request(input, init);
      requests.push(request);
      const answer = answers[`${request.method} ${new URL(request.url).pathname}`];
      return answer?.clone() ?? Promise.reject(new Error(`No answer for ${request.url}`));
    },
  });
  render(
    <QueryClientProvider client={new QueryClient(QUERY_DEFAULTS)}>
      <RouterProvider router={createMemoryRouter(createRoutes(), { initialEntries: [path] })} />
    </QueryClientProvider>,
  );
  return requests;
}

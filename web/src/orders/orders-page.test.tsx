import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test } from "vitest";
import type { OrderPage } from "../api";
import { openPage } from "../testing";

const PAGE: OrderPage = {
  total: 100,
  orders: [
    {
      order_id: "ORDER-1",
      category: "home",
      order_value: 800,
      cod_rto: 0.2,
      action: "OTP",
      expected_contribution: 120,
    },
  ],
};

const openOrders = (search: string) =>
  openPage(`/orders${search}`, { "GET /api/orders": Response.json(PAGE) });

const lastQuery = (requests: Request[]) =>
  Object.fromEntries(new URL(requests.at(-1)?.url ?? "").searchParams);

test("the address bar decides the filter and the page", async () => {
  const requests = openOrders("?action=OTP&page=3");

  await screen.findByRole("link", { name: "ORDER-1" });

  expect(lastQuery(requests)).toEqual({ action: "OTP", offset: "24", limit: "12" });
});

test("a nonsense address shows the first page of all orders", async () => {
  const requests = openOrders("?action=GIFT&page=-4");

  await screen.findByRole("link", { name: "ORDER-1" });

  expect(lastQuery(requests)).toEqual({ offset: "0", limit: "12" });
});

test("the next page keeps the filter, and a new filter starts at the first page", async () => {
  const requests = openOrders("?action=OTP&page=2");

  await userEvent.click(await screen.findByRole("link", { name: "Next" }));
  await screen.findByText("Page 3 of 9");
  expect(lastQuery(requests)).toEqual({ action: "OTP", offset: "24", limit: "12" });

  await userEvent.click(screen.getByRole("link", { name: "Accept cash" }));
  await screen.findByText("Page 1 of 9");
  expect(lastQuery(requests)).toEqual({ action: "COD", offset: "0", limit: "12" });
});

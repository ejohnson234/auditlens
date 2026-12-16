// @vitest-environment jsdom
import React from "react";
import { render, screen, cleanup, fireEvent } from "@testing-library/react";
import { afterEach, it, expect, vi } from "vitest";
import { Schedule, App } from "./main";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
it("warns when source controls are absent", () => {
  render(
    <Schedule
      r={{ status: "Unverified", issues: [], rows: 2, schedule: [] }}
    />,
  );
  expect(screen.getByText(/Source completeness has not/)).toBeTruthy();
});
it("displays a signed control variance and blocks the batch", () => {
  render(
    <Schedule
      r={{
        status: "Mismatch",
        issues: [],
        rows: 2,
        schedule: [
          { metric: "1000", source: 121, observed: 21, difference: -100 },
        ],
      }}
    />,
  );
  expect(screen.getByText("-$1.00")).toBeTruthy();
  expect(screen.getByText(/Batch blocked/)).toBeTruthy();
});
it("keeps invalid access out of the workspace", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({
      ok: false,
      json: async () => ({ detail: "Invalid access key" }),
    })),
  );
  render(<App />);
  fireEvent.change(screen.getByLabelText("Access key"), {
    target: { value: "test" },
  });
  fireEvent.click(screen.getByText("Open workspace"));
  expect(await screen.findByText(/Invalid access key/)).toBeTruthy();
  expect(screen.queryByText("Overview")).toBeNull();
});
it("filters controlled trial accounts without hiding missing controls", () => {
  const row = {
    control: { opening: 100, closing: 100 },
    debit: 0,
    credit: 0,
    calculated: 100,
    difference: 0,
    issues: [],
    missing: [],
  };
  render(
    <Schedule
      r={{
        scope: {
          entity: "West",
          ledger: "GL",
          period: "2025-02",
          currency: "CAD",
        },
        status: "Unverified",
        errors: [],
        issues: [],
        rows: 2,
        schedule: [],
        trial: [
          { ...row, account: "Cash", status: "Reconciled" },
          {
            ...row,
            account: "Sales",
            status: "Unverified",
            missing: ["prior"],
          },
        ],
      }}
    />,
  );
  expect(screen.getByText("Cash")).toBeTruthy();
  fireEvent.click(screen.getByLabelText("Exceptions only"));
  expect(screen.queryByText("Cash")).toBeNull();
  expect(screen.getByText("Sales")).toBeTruthy();
});
it("hides export and import controls for readers and reports evaluation failures", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          engagement: { role: "reader", organization: "Example" },
          batches: [],
          runs: [],
        }),
      })
      .mockResolvedValueOnce({
        ok: false,
        json: async () => ({ detail: "Evaluation unavailable" }),
      }),
  );
  render(<App />);
  fireEvent.change(screen.getByLabelText("Access key"), {
    target: { value: "test" },
  });
  fireEvent.click(screen.getByText("Open workspace"));
  fireEvent.click(await screen.findByText("Evaluation"));
  expect(await screen.findByText(/Evaluation unavailable/)).toBeTruthy();
  expect(screen.queryByText("Import center")).toBeNull();
  expect(screen.queryByText("Excel")).toBeNull();
});

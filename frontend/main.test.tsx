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

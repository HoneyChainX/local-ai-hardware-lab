import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import Home from "@/app/page";

const assessment = {
  estimator_version: "0.1.1",
  compatibility: { status: "documented", reasons: ["Conditional only"], sources: [] },
  theoretical_fit: "fits",
  fit_state: "supported",
  missing_fields: [],
  evidence: "experimental",
  saved: false,
};

it("loads and submits an explicit current-input snapshot", async () => {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => assessment });
  vi.stubGlobal("fetch", fetchMock);
  render(<Home />);
  const panel = within(screen.getByRole("region", { name: "Developer decision tools" }));
  expect(fetchMock).not.toHaveBeenCalled();
  fireEvent.click(panel.getByRole("button", { name: "Load decision inputs" }));
  expect(fetchMock).not.toHaveBeenCalled();
  fireEvent.click(panel.getByRole("button", { name: "Run decision tool" }));
  expect(await panel.findByText("Conditional only")).toBeInTheDocument();
  expect(fetchMock.mock.calls[0][0]).toBe("/api/developer/v1/compatibility");
  expect(JSON.parse(fetchMock.mock.calls[0][1].body).workload.context_tokens).toBe(4096);
});

it("rejects an unexpected measured response", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
    ok: true, json: async () => ({ ...assessment, evidence: "measured" }),
  }));
  render(<Home />);
  const panel = within(screen.getByRole("region", { name: "Developer decision tools" }));
  fireEvent.click(panel.getByRole("button", { name: "Load decision inputs" }));
  fireEvent.click(panel.getByRole("button", { name: "Run decision tool" }));
  expect(await panel.findByRole("alert")).toHaveTextContent("No result confirmed");
  expect(panel.queryByText("Conditional only")).not.toBeInTheDocument();
});

it("shows a cost scenario without inventing a performance ratio", async () => {
  const fetchMock = vi.fn().mockResolvedValue({
    ok: true, json: async () => ({
      purchase_price: "1000", price_date: "2026-12-12", currency: "ILS",
      energy_kwh: "25", energy_cost: "15", total_cost: "1015",
      throughput_per_currency: null,
      performance_status: "qualified_comparable_evidence_unavailable",
      evidence: "caller_supplied_scenario",
    }),
  });
  vi.stubGlobal("fetch", fetchMock);
  render(<Home />);
  const panel = within(screen.getByRole("region", { name: "Developer decision tools" }));
  fireEvent.change(panel.getByLabelText("Decision tool"), { target: { value: "cost" } });
  fireEvent.change(panel.getByLabelText("Decision request (JSON)"), {
    target: { value: JSON.stringify({
      purchase_price: "1000", price_date: "2026-12-12", currency: "ILS",
      average_watts: "250", hours: "100", tariff_per_kwh: "0.6",
    }) },
  });
  fireEvent.click(panel.getByRole("button", { name: "Run decision tool" }));
  expect(await panel.findByText("Total: 1015 ILS")).toBeInTheDocument();
  expect(panel.getByText(/no qualified comparable measurements/)).toBeInTheDocument();
  expect(fetchMock.mock.calls[0][0]).toBe("/api/developer/v1/cost");
});

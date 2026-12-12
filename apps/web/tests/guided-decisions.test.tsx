import { fireEvent, render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import Home from "@/app/page";

const assessment = {
  estimator_version: "0.1.1",
  compatibility: { status: "documented", reasons: ["Guided conditional result"], sources: [] },
  theoretical_fit: "fits", fit_state: "supported", missing_fields: [],
  evidence: "experimental", saved: false,
};

it("runs guided compatibility without editing JSON and marks changes stale", async () => {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => assessment });
  vi.stubGlobal("fetch", fetchMock);
  render(<Home />);
  const panel = within(screen.getByRole("region", { name: "Guided AI decisions" }));
  expect(fetchMock).not.toHaveBeenCalled();
  fireEvent.click(panel.getByRole("button", { name: "Run guided decision" }));
  expect(await panel.findByText("Guided conditional result")).toBeInTheDocument();
  expect(fetchMock.mock.calls[0][0]).toBe("/api/developer/v1/compatibility");
  fireEvent.change(screen.getByLabelText("Context tokens per request"), { target: { value: "8192" } });
  expect(panel.queryByText("Guided conditional result")).not.toBeInTheDocument();
  expect(panel.getByText(/Inputs changed/)).toBeInTheDocument();
});

it("requires explicit review for a context comparison", () => {
  render(<Home />);
  const panel = within(screen.getByRole("region", { name: "Guided AI decisions" }));
  fireEvent.change(panel.getByLabelText("Guided decision type"), { target: { value: "optimize" } });
  fireEvent.change(panel.getByLabelText("Alternative context tokens"), { target: { value: "8192" } });
  const run = panel.getByRole("button", { name: "Run guided decision" });
  expect(run).toBeDisabled();
  fireEvent.click(panel.getByRole("checkbox", { name: /reviewed the overhead assumptions/ }));
  expect(run).toBeEnabled();
  fireEvent.change(panel.getByLabelText("Alternative context tokens"), { target: { value: "16384" } });
  expect(run).toBeDisabled();
});

it("sends explicit cost fields without any invented defaults", async () => {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => ({
    purchase_price: "1000", price_date: "2026-12-12", currency: "ILS", energy_kwh: "25",
    energy_cost: "15", total_cost: "1015", throughput_per_currency: null,
    performance_status: "qualified_comparable_evidence_unavailable", evidence: "caller_supplied_scenario",
  }) });
  vi.stubGlobal("fetch", fetchMock);
  render(<Home />);
  const panel = within(screen.getByRole("region", { name: "Guided AI decisions" }));
  fireEvent.change(panel.getByLabelText("Guided decision type"), { target: { value: "cost" } });
  const run = panel.getByRole("button", { name: "Run guided decision" });
  expect(run).toBeDisabled();
  for (const [label, value] of Object.entries({
    "Purchase price": "1000", "Price observation date": "2026-12-12",
    "Currency code": "ils", "Average system power (watts)": "250",
    "Total operating hours": "100", "Electricity price per kWh": "0.6",
  })) {
    fireEvent.change(panel.getByLabelText(label, { exact: true }), { target: { value } });
  }
  expect(run).toBeEnabled();
  fireEvent.click(run);
  expect(await panel.findByText("Total: 1015 ILS")).toBeInTheDocument();
  expect(fetchMock.mock.calls[0][0]).toBe("/api/developer/v1/cost");
  expect(JSON.parse(fetchMock.mock.calls[0][1].body).currency).toBe("ILS");
});

import {
  fireEvent,
  render,
  screen,
  within,
  waitFor,
} from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import Home from "@/app/page";
import predictions from "./fixtures/predictions.json";

describe("memory budgeting workflow", () => {
  it("displays evidence, independent budgets, and analytical caveats", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue({ ok: true, json: async () => predictions[0] });
    vi.stubGlobal("fetch", fetchMock);
    render(<Home />);
    fireEvent.click(
      screen.getByRole("button", { name: "Estimate first computer" }),
    );
    const result = await screen.findByRole("article", {
      name: /Result for Synthetic 12/,
    });
    expect(within(result).getByText("experimental")).toBeInTheDocument();
    expect(
      within(result).getByText(/not a verified hardware or model result/),
    ).toBeInTheDocument();
    expect(
      within(result).getByRole("region", { name: "GPU budget" }),
    ).toBeInTheDocument();
    expect(
      within(result).getByRole("region", { name: "System RAM budget" }),
    ).toBeInTheDocument();
    expect(
      within(result).getByText(
        /not calibrated statistical prediction intervals/,
      ),
    ).toBeInTheDocument();
    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/simulate");
  });

  it("sends one shared model and workload for comparison", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue({ ok: true, json: async () => ({ predictions }) });
    vi.stubGlobal("fetch", fetchMock);
    render(<Home />);
    fireEvent.click(screen.getByRole("button", { name: /Compare computers/ }));
    await screen.findByRole("table");
    const [url, options] = fetchMock.mock.calls[0];
    const body = JSON.parse(options.body);
    expect(url).toBe("/api/v1/compare");
    expect(body.workload.context_tokens).toBe(4096);
    expect(body.configurations).toHaveLength(2);
    expect(
      body.configurations.every(
        (computer: object) => !("workload" in computer),
      ),
    ).toBe(true);
    expect(screen.getByRole("caption")).toHaveTextContent(
      /Same model artifact and workload/,
    );
  });

  it("marks prior results stale after editing inputs", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({ ok: true, json: async () => predictions[0] }),
    );
    render(<Home />);
    fireEvent.click(
      screen.getByRole("button", { name: "Estimate first computer" }),
    );
    await screen.findByRole("article");
    fireEvent.change(screen.getByLabelText("Context tokens per request"), {
      target: { value: "8192" },
    });
    expect(screen.getByRole("status")).toHaveTextContent(/Inputs have changed/);
  });

  it("shows validation errors without inventing a result", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue({
          ok: false,
          status: 422,
          json: async () => ({
            detail: [{ msg: "lower must not exceed upper" }],
          }),
        }),
    );
    render(<Home />);
    fireEvent.click(
      screen.getByRole("button", { name: "Estimate first computer" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      /lower must not exceed upper/,
    );
    expect(screen.queryByRole("article")).not.toBeInTheDocument();
  });

  it("shows service failures and releases the controls", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
    render(<Home />);
    fireEvent.click(
      screen.getByRole("button", { name: "Estimate first computer" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      /service could not be reached/,
    );
    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: "Estimate first computer" }),
      ).toBeEnabled(),
    );
  });

  it("keeps partial overhead ranges unknown instead of filling a missing bound", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue({ ok: true, json: async () => predictions[0] });
    vi.stubGlobal("fetch", fetchMock);
    render(<Home />);
    const computer = screen.getByRole("region", { name: "Computer 1" });
    const field = within(computer).getByRole("group", {
      name: "RAM process buffers (GiB)",
    });
    fireEvent.change(within(field).getByLabelText("Lower"), {
      target: { value: "" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Estimate first computer" }),
    );
    await screen.findByRole("article");
    const body = JSON.parse(fetchMock.mock.calls[0][1].body);
    expect(body.configuration.memory.ram_process).toBeNull();
    expect(within(field).getByLabelText("Upper")).toHaveValue(1);
  });
});

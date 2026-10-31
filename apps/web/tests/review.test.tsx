import {
  fireEvent,
  render,
  screen,
  within,
  waitFor,
} from "@testing-library/react";
import { expect, it, vi } from "vitest";
import Home from "@/app/page";
import { runEstimate, formatBytes, type SimulationRequest } from "@/lib/api";
import predictions from "./fixtures/predictions.json";

it("keeps partial range drafts when another computer is removed", () => {
  render(<Home />);
  fireEvent.click(screen.getByRole("button", { name: /Add computer/ }));
  const second = screen.getByRole("region", { name: "Computer 2" });
  const range = within(second).getByRole("group", {
    name: "RAM process buffers (GiB)",
  });
  fireEvent.change(within(range).getByLabelText("Lower"), {
    target: { value: "" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Remove computer 3" }));
  const after = within(
    screen.getByRole("region", { name: "Computer 2" }),
  ).getByRole("group", { name: "RAM process buffers (GiB)" });
  expect(within(after).getByLabelText("Upper")).toHaveValue(1);
});

it("can estimate the first computer while another computer has an incomplete label", async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValue({ ok: true, json: async () => predictions[0] });
  vi.stubGlobal("fetch", fetchMock);
  render(<Home />);
  const second = screen.getByRole("region", { name: "Computer 2" });
  fireEvent.change(within(second).getByLabelText("Computer label"), {
    target: { value: "" },
  });
  fireEvent.click(
    screen.getByRole("button", { name: "Estimate first computer" }),
  );
  await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
});

it("rejects malformed success bodies before rendering a prediction", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({ ok: true, json: async () => ({}) }),
  );
  await expect(
    runEstimate("simulate", predictions[0].result.inputs as SimulationRequest),
  ).rejects.toThrow(/invalid|unexpected/i);
});

it("does not turn non-finite inputs into null metadata", async () => {
  const fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
  const request = structuredClone(
    predictions[0].result.inputs,
  ) as SimulationRequest;
  request.configuration.hardware.ram_bytes = Infinity;
  await expect(runEstimate("simulate", request)).rejects.toThrow(/finite/);
  expect(fetchMock).not.toHaveBeenCalled();
});

it("rejects unsubstantiated measured evidence in this experimental MVP", async () => {
  const measured = structuredClone(predictions[0]);
  measured.result.evidence.level = "measured";
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({ ok: true, json: async () => measured }),
  );
  await expect(
    runEstimate("simulate", predictions[0].result.inputs as SimulationRequest),
  ).rejects.toThrow(/invalid result/);
});

it("rejects comparison results for different workloads", async () => {
  const different = structuredClone(predictions);
  different[1].result.inputs.workload.batch_tokens += 1;
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ predictions: different }),
    }),
  );
  await expect(
    runEstimate("compare", {
      model: predictions[0].result.inputs.model,
      workload: predictions[0].result.inputs.workload,
      configurations: predictions.map((p) => p.result.inputs.configuration),
    } as Parameters<typeof runEstimate>[1]),
  ).rejects.toThrow(/invalid result/);
});

it("times out stalled requests and reports an unknown save status", async () => {
  vi.useFakeTimers();
  try {
    vi.stubGlobal(
      "fetch",
      vi.fn(
        (_url, init) =>
          new Promise((_resolve, reject) => {
            init.signal.addEventListener("abort", () =>
              reject(new Error("aborted")),
            );
          }),
      ),
    );
    const pending = runEstimate(
      "simulate",
      predictions[0].result.inputs as SimulationRequest,
    );
    const check = expect(pending).rejects.toThrow(
      /timed out.*save status is unknown/,
    );
    await vi.advanceTimersByTimeAsync(15_000);
    await check;
  } finally {
    vi.useRealTimers();
  }
});

it("shows small nonzero and negative byte counts without rounding to zero", () => {
  expect(formatBytes(1)).toBe("1 byte");
  expect(formatBytes(1024)).toBe("1,024 bytes");
  expect(formatBytes(-1)).toBe("-1 byte");
  expect(formatBytes(0)).toBe("0 GiB");
});

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const api = "https://api.example.invalid";
const healthy = { status: "ok" };
const fetchMock = vi.fn<typeof fetch>();

type HealthClient = {
  checkHealth(options?: { timeoutMs?: number }): Promise<{ status: "ok" }>;
};

describe("S1: browser health client", () => {
  let checkHealth: HealthClient["checkHealth"];

  beforeEach(async () => {
    vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", api);
    vi.stubGlobal("fetch", fetchMock);
    // Load the real client outside rejection assertions so import errors always fail.
    const client = await vi.importActual<HealthClient>("../lib/health");
    checkHealth = client.checkHealth;
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
    fetchMock.mockReset();
  });

  it("requests public health without credentials or caching", async () => {
    fetchMock.mockResolvedValueOnce(Response.json(healthy));

    await expect(checkHealth()).resolves.toStrictEqual(healthy);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [input, options] = fetchMock.mock.calls[0];
    const request = new Request(input, options);
    expect(request.url).toBe(api + "/health");
    expect(request.method).toBe("GET");
    expect(request.credentials).toBe("omit");
    expect(request.cache).toBe("no-store");
    expect(request.headers.has("Authorization")).toBe(false);
  });

  it.each([
    ["missing status", {}],
    ["wrong status", { status: "down" }],
    ["wrong type", { status: true }],
    ["extra fields", { ...healthy, detail: "unexpected" }],
    ["null", null],
    ["array", [healthy]],
  ] as const)("rejects a 200 response with %s", async (_, body) => {
    fetchMock.mockResolvedValueOnce(Response.json(body));
    await expect(checkHealth()).rejects.toThrow();
  });

  it("rejects invalid JSON", async () => {
    fetchMock.mockResolvedValueOnce(new Response("not JSON"));
    await expect(checkHealth()).rejects.toThrow();
  });

  it.each([202, 503])("rejects HTTP %i even with a healthy body", async (status) => {
    fetchMock.mockResolvedValueOnce(Response.json(healthy, { status }));
    await expect(checkHealth()).rejects.toThrow();
  });

  it("can retry after a network failure", async () => {
    fetchMock
      .mockRejectedValueOnce(new TypeError("Network unavailable"))
      .mockResolvedValueOnce(Response.json(healthy));
    await expect(checkHealth()).rejects.toThrow();
    await expect(checkHealth()).resolves.toStrictEqual(healthy);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("aborts a stalled request at the supplied timeout", async () => {
    let signal: AbortSignal | undefined;
    fetchMock.mockImplementationOnce((input, options) => {
      const request = new Request(input, options);
      signal = request.signal;
      return new Promise<Response>((_, reject) => {
        request.signal.addEventListener("abort", () => reject(request.signal.reason));
      });
    });
    await expect(checkHealth({ timeoutMs: 25 })).rejects.toThrow();
    expect(signal?.aborted).toBe(true);
  });

  it.each([undefined, "", "   "])(
    "rejects missing or blank configuration (%s) before fetching",
    async (value) => {
      vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", value);
      await expect(checkHealth()).rejects.toThrow();
      expect(fetchMock).not.toHaveBeenCalled();
    },
  );
});

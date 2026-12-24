type Health = { status: "ok" };

export class ConfigurationError extends Error {}

export async function checkHealth({
  timeoutMs = 5000,
  signal,
}: { timeoutMs?: number; signal?: AbortSignal } = {}): Promise<Health> {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (!base) throw new ConfigurationError("Missing API address");

  const timeout = AbortSignal.timeout(timeoutMs);
  const response = await fetch(base.replace(/\/+$/, "") + "/health", {
    credentials: "omit",
    cache: "no-store",
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  });
  if (response.status !== 200) throw new Error("API unavailable");

  const data: unknown = await response.json();
  if (
    !data ||
    typeof data !== "object" ||
    !("status" in data) ||
    data.status !== "ok" ||
    Object.keys(data).length !== 1
  ) {
    throw new Error("Unexpected health response");
  }
  return { status: "ok" };
}

export interface HealthResponse {
  status: string;
}

const API_BASE_URL = (import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000").replace(/\/+$/, "");

/**
 * Calls FastAPI GET /health with a timeout and explicit HTTP status checking.
 */
export async function checkBackendHealth(timeoutMs = 10_000): Promise<HealthResponse> {
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: "GET",
      signal: controller.signal,
    });

    if (!response.ok) {
      throw new Error(`Backend responded with HTTP ${response.status}`);
    }

    const data: unknown = await response.json();
    if (
      typeof data !== "object" ||
      data === null ||
      typeof (data as { status?: unknown }).status !== "string"
    ) {
      throw new Error("Unexpected response format from backend.");
    }

    return { status: (data as { status: string }).status };
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new Error("Request timed out while contacting the backend.");
    }
    throw error instanceof Error
      ? error
      : new Error("Could not connect to backend.");
  } finally {
    window.clearTimeout(timeoutId);
  }
}

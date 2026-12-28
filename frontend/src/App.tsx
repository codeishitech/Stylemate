import { useState } from "react";
import { checkBackendHealth } from "./services/api";

type ConnectionState =
  | { kind: "idle"; message: string }
  | { kind: "loading"; message: string }
  | { kind: "connected"; message: string }
  | { kind: "error"; message: string };

const NAV_ITEMS = ["Discover", "Shop the Look", "My Wardrobe"] as const;

export default function App() {
  const [connection, setConnection] = useState<ConnectionState>({
    kind: "idle",
    message: "Backend not checked yet.",
  });

  async function handleCheckBackend() {
    setConnection({ kind: "loading", message: "Checking backend connection..." });

    try {
      const result = await checkBackendHealth();
      setConnection({
        kind: "connected",
        message: `Backend connected: ${result.status}`,
      });
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Could not connect to backend.";
      setConnection({ kind: "error", message });
    }
  }

  const statusColor =
    connection.kind === "connected"
      ? "text-emerald-800"
      : connection.kind === "error"
        ? "text-red-700"
        : "text-muted";

  return (
    <div className="min-h-screen bg-cream text-espresso">
      <header className="flex items-center justify-between px-[8%] py-6">
        <a href="/" className="text-2xl font-bold tracking-tight">
          Stylemate.
        </a>
        <nav aria-label="Primary" className="hidden gap-7 text-sm sm:flex">
          {NAV_ITEMS.map((item) => (
            <span
              key={item}
              className="cursor-default text-muted"
              title="Coming in an upcoming milestone"
            >
              {item}
            </span>
          ))}
        </nav>
      </header>

      <main className="mx-auto max-w-2xl px-6 py-32 text-center sm:py-40">
        <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
          From Inspiration to Your Wardrobe.
        </h1>
        <p className="mt-5 text-lg text-muted">
          Your personal AI-powered fashion companion.
        </p>

        <button
          type="button"
          onClick={handleCheckBackend}
          disabled={connection.kind === "loading"}
          className="mt-8 cursor-pointer bg-espresso px-7 py-3.5 text-sm font-medium text-white transition-colors hover:bg-espresso-hover disabled:cursor-not-allowed disabled:opacity-60"
        >
          {connection.kind === "loading" ? "Connecting..." : "Connect to Stylemate"}
        </button>

        <p role="status" aria-live="polite" className={`mt-4 text-sm ${statusColor}`}>
          {connection.message}
        </p>
      </main>
    </div>
  );
}

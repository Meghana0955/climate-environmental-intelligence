import { describe, expect, it } from "vitest";
import { normalizeBackendUrl } from "./backend-url";

describe("normalizeBackendUrl", () => {
  it.each([
    ["https://app.onrender.com", "https://app.onrender.com"],
    ["https://app.onrender.com/", "https://app.onrender.com"],
    ["https://app.onrender.com//", "https://app.onrender.com"],
    ["https://app.onrender.com/api", "https://app.onrender.com"],
    ["https://app.onrender.com/api/", "https://app.onrender.com"],
    ["https://app.onrender.com/health", "https://app.onrender.com"],
    ["https://app.onrender.com/docs", "https://app.onrender.com"],
    ["  https://app.onrender.com/  ", "https://app.onrender.com"],
    ['"https://app.onrender.com"', "https://app.onrender.com"],
    ["app.onrender.com", "https://app.onrender.com"],
    ["https://app.onrender.com?x=1", "https://app.onrender.com"],
    ["http://localhost:8010", "http://localhost:8010"],
    ["http://localhost:8010/", "http://localhost:8010"],
  ])("%s -> %s", (input, expected) => {
    expect(normalizeBackendUrl(input)).toBe(expected);
  });

  it("falls back to the local backend when unset or blank", () => {
    expect(normalizeBackendUrl(undefined)).toBe("http://127.0.0.1:8010");
    expect(normalizeBackendUrl("   ")).toBe("http://127.0.0.1:8010");
  });

  it("keeps a path that is part of a real address", () => {
    expect(normalizeBackendUrl("https://host.example.com/backend")).toBe("https://host.example.com/backend");
  });
});

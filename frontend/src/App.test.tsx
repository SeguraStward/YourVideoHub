import { render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { App } from "./App";
import { server } from "./test/server";

describe("App", () => {
  it("shows the product name", () => {
    render(<App />);

    expect(screen.getByRole("heading", { name: "YourVideoHub" })).toBeInTheDocument();
  });

  it("shows API status and version when the backend is healthy", async () => {
    render(<App />);

    expect(await screen.findByText("API online · v0.1.0")).toBeInTheDocument();
  });

  it("shows an error when the backend is unreachable", async () => {
    server.use(http.get("/api/health", () => HttpResponse.json({}, { status: 503 })));

    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent("API unreachable");
  });
});

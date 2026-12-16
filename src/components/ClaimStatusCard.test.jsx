import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import ClaimStatusCard from "./ClaimStatusCard";

// Mock the fetch API used inside the component
global.fetch = jest.fn(() =>
  Promise.resolve({
    ok: true,
    json: () => Promise.resolve({ status: "claimed", claimant: "alice" }),
  })
);

describe("ClaimStatusCard component", () => {
  afterEach(() => {
    jest.clearAllMocks();
  });

  test("renders with initial open state", () => {
    render(<ClaimStatusCard issueNumber={123} initialStatus="open" />);
    expect(screen.getByText(/Bounty #123/i)).toBeInTheDocument();
    expect(screen.getByText(/Open – No claimant yet/i)).toBeInTheDocument();
  });

  test("shows loading spinner on refresh click", async () => {
    render(<ClaimStatusCard issueNumber={123} initialStatus="open" />);
    const button = screen.getByRole("button", { name: /Refresh claim status/i });
    fireEvent.click(button);
    expect(button).toBeDisabled();
    expect(await screen.findByRole("img", { hidden: true })).toBeInTheDocument(); // spinner SVG
  });

  test("updates status after successful fetch", async () => {
    render(<ClaimStatusCard issueNumber={123} initialStatus="open" />);
    const button = screen.getByRole("button", { name: /Refresh claim status/i });
    fireEvent.click(button);
    // Wait for fetch promise to resolve and UI to update
    const claimedText = await screen.findByText(/alice claimed this bounty/i);
    expect(claimedText).toBeInTheDocument();
    expect(fetch).toHaveBeenCalledTimes(1);
  });
});

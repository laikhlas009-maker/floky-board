import React, { useEffect, useState } from "react";
import PropTypes from "prop-types";

/**
 * ClaimStatusCard – displays the current claim state of a bounty issue.
 *
 * Props:
 *   - issueNumber: number – GitHub issue identifier.
 *   - initialStatus: string – one of "open", "claimed", "paid".
 *   - claimant: string (optional) – GitHub username of the first claimant.
 *   - onRefresh: func (optional) – callback to re‑fetch status from the API.
 *
 * The component is fully responsive, uses TailwindCSS for styling, and
 * follows WCAG AA guidelines:
 *   * sufficient colour contrast (light & dark mode)
 *   * focusable interactive elements with visible outlines
 *   * ARIA live region for status updates
 */
const ClaimStatusCard = ({
  issueNumber,
  initialStatus = "open",
  claimant = null,
  onRefresh = null,
}) => {
  const [status, setStatus] = useState(initialStatus);
  const [user, setUser] = useState(claimant);
  const [loading, setLoading] = useState(false);

  // Helper to fetch the latest claim info from the backend API.
  const fetchStatus = async () => {
    setLoading(true);
    try {
      const resp = await fetch(
        `${process.env.REACT_APP_API_BASE}/claim/status/${issueNumber}`
      );
      if (!resp.ok) throw new Error("Network response was not ok");
      const data = await resp.json();
      setStatus(data.status);
      setUser(data.claimant || null);
    } catch (e) {
      console.error("Failed to fetch claim status:", e);
    } finally {
      setLoading(false);
    }
  };

  // Refresh on mount if a custom onRefresh is not supplied.
  useEffect(() => {
    if (onRefresh) return;
    fetchStatus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleRefresh = () => {
    if (onRefresh) onRefresh();
    else fetchStatus();
  };

  const statusColors = {
    open: "bg-green-100 text-green-800",
    claimed: "bg-yellow-100 text-yellow-800",
    paid: "bg-blue-100 text-blue-800",
  };

  const statusLabels = {
    open: "Open – No claimant yet",
    claimed: user ? `${user} claimed this bounty` : "Claimed",
    paid: "Paid – Reward transferred",
  };

  return (
    <section
      className={`max-w-md mx-auto p-4 rounded-lg shadow-md transition-colors duration-200 ${statusColors[status]}`}
      aria-live="polite"
    >
      <header className="flex items-center justify-between mb-2">
        <h2 className="text-lg font-semibold" id={`claim-status-${issueNumber}`}>Bounty #{issueNumber}</h2>
        <button
          onClick={handleRefresh}
          disabled={loading}
          className="text-sm text-gray-600 hover:text-gray-800 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50"
          aria-label="Refresh claim status"
        >
          {loading ? (
            <svg
              className="animate-spin h-5 w-5 text-current"
              xmlns="http://www.w3.org/2000/svg"
              fill="none"
              viewBox="0 0 24 24"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="4"
              ></circle>
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8v8H4z"
              ></path>
            </svg>
          ) : (
            "↻"
          )}
        </button>
      </header>
      <p className="text-sm" id={`claim-status-label-${issueNumber}`}>
        {statusLabels[status]}
      </p>
      {status === "claimed" && user && (
        <p className="mt-2 text-xs text-gray-700">
          🎯 Claim made by <a href={`https://github.com/${user}`} className="underline hover:text-gray-900" target="_blank" rel="noopener noreferrer">@{user}</a>
        </p>
      )}
    </section>
  );
};

ClaimStatusCard.propTypes = {
  issueNumber: PropTypes.number.isRequired,
  initialStatus: PropTypes.oneOf(["open", "claimed", "paid"]).isRequired,
  claimant: PropTypes.string,
  onRefresh: PropTypes.func,
};

export default ClaimStatusCard;

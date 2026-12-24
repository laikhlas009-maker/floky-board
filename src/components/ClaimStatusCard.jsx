/*
 * ClaimStatusCard.jsx
 * -----------------
 * UI component used on the bounty‑board to display the current claim status of a bounty.
 *
 * New requirements (as of issue #116):
 *   • Support additional claim states: "pending", "rejected", "completed".
 *   • Show the claimant's GitHub handle when a claim is made.
 *   • Provide an accessible "Claim" button when the bounty is unclaimed.
 *   • Gracefully handle unknown or malformed state values.
 *   • Use TailwindCSS for styling and keep the component fully responsive.
 *   • Export a default functional component with PropTypes for runtime validation.
 */

import React from "react";
import PropTypes from "prop-types";

/**
 * Mapping of internal claim states to human‑readable labels and colors.
 */
const STATE_CONFIG = {
  unclaimed: { label: "Unclaimed", bg: "bg-gray-100", text: "text-gray-800" },
  pending: { label: "Pending Review", bg: "bg-yellow-100", text: "text-yellow-800" },
  claimed: { label: "Claimed", bg: "bg-blue-100", text: "text-blue-800" },
  rejected: { label: "Rejected", bg: "bg-red-100", text: "text-red-800" },
  completed: { label: "Completed", bg: "bg-green-100", text: "text-green-800" },
};

/**
 * ClaimStatusCard – displays the current claim status of a bounty.
 *
 * @param {Object} props
 * @param {string} props.state - One of "unclaimed", "pending", "claimed", "rejected", "completed".
 * @param {string} [props.claimant] - GitHub username of the claimant (if any).
 * @param {function} [props.onClaim] - Callback invoked when the user clicks the "Claim" button.
 * @param {boolean} [props.disabled] - Disable the claim button (e.g., when a claim is in progress).
 */
export default function ClaimStatusCard({ state, claimant, onClaim, disabled }) {
  const config = STATE_CONFIG[state] || {
    label: "Unknown",
    bg: "bg-gray-200",
    text: "text-gray-900",
  };

  const isClaimable = state === "unclaimed" && typeof onClaim === "function";

  return (
    <div
      className={`flex items-center justify-between p-4 rounded-md shadow-sm ${config.bg} ${config.text}`}
      role="region"
      aria-label={`Bounty claim status: ${config.label}`}
    >
      <div className="flex flex-col">
        <span className="font-semibold text-sm uppercase">{config.label}</span>
        {claimant && (
          <span className="text-xs mt-1">
            Claimant: <a href={`https://github.com/${claimant}`} target="_blank" rel="noopener noreferrer" className="underline hover:text-blue-600">@{claimant}</a>
          </span>
        )}
      </div>
      {isClaimable && (
        <button
          type="button"
          onClick={onClaim}
          disabled={disabled}
          className="ml-4 px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-400 disabled:opacity-50"
          aria-disabled={disabled}
        >
          Claim
        </button>
      )}
    </div>
  );
}

ClaimStatusCard.propTypes = {
  state: PropTypes.oneOf(["unclaimed", "pending", "claimed", "rejected", "completed"]).isRequired,
  claimant: PropTypes.string,
  onClaim: PropTypes.func,
  disabled: PropTypes.bool,
};

ClaimStatusCard.defaultProps = {
  claimant: null,
  onClaim: null,
  disabled: false,
};

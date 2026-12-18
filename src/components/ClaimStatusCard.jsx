import React from 'react';
import PropTypes from 'prop-types';

/**
 * ClaimStatusCard
 *
 * Props:
 *  - status: one of 'available', 'claimed', 'paid'
 *  - bountyAmount: number (USD)
 *  - commission: number (USD)
 *  - claimant: string (GitHub username) or null
 *  - paymentLink: string URL or null
 *  - onClaim: function() – callback when user clicks claim button
 *  - onPay: function() – callback when user clicks pay button (for admins)
 */
const ClaimStatusCard = ({
  status,
  bountyAmount,
  commission,
  claimant,
  paymentLink,
  onClaim,
  onPay,
}) => {
  const isClaimed = status === 'claimed' || status === 'paid';
  const isPaid = status === 'paid';

  const formattedAmount = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
  }).format(bountyAmount);

  const formattedCommission = new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
  }).format(commission);

  return (
    <div
      className="max-w-sm mx-auto bg-white dark:bg-gray-800 rounded-xl shadow-md overflow-hidden md:max-w-2xl"
      role="region"
      aria-labelledby="claim-status-title"
    >
      <div className="md:flex">
        <div className="p-4 flex-1">
          <div className="uppercase tracking-wide text-sm text-indigo-500 font-semibold">
            <span id="claim-status-title">Bounty Claim Status</span>
          </div>
          <h1 className="block mt-1 text-lg leading-tight font-medium text-black dark:text-white">
            {formattedAmount}
          </h1>
          <p className="mt-2 text-gray-500 dark:text-gray-300">
            {isClaimed
              ? `Claimed by @${claimant}`
              : 'Available for claim'}
          </p>
          {isClaimed && (
            <p className="mt-1 text-sm text-green-600 dark:text-green-400">
              Commission: {formattedCommission}
            </p>
          )}
          {isPaid && paymentLink && (
            <p className="mt-2 text-sm">
              Payment received: <a href={paymentLink} target="_blank" rel="noopener noreferrer" className="text-indigo-600 hover:underline">View Transaction</a>
            </p>
          )}
        </div>
        <div className="p-4 flex flex-col justify-between">
          {!isClaimed && (
            <button
              onClick={onClaim}
              className="mt-2 px-4 py-2 bg-indigo-600 text-white rounded hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              aria-label="Claim this bounty"
            >
              Claim
            </button>
          )}
          {isPaid && onPay && (
            <button
              onClick={onPay}
              className="mt-2 px-4 py-2 bg-green-600 text-white rounded hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500"
              aria-label="Mark as paid"
            >
              Mark as Paid
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

ClaimStatusCard.propTypes = {
  status: PropTypes.oneOf(['available', 'claimed', 'paid']).isRequired,
  bountyAmount: PropTypes.number.isRequired,
  commission: PropTypes.number.isRequired,
  claimant: PropTypes.string,
  paymentLink: PropTypes.string,
  onClaim: PropTypes.func,
  onPay: PropTypes.func,
};

ClaimStatusCard.defaultProps = {
  claimant: null,
  paymentLink: null,
  onClaim: () => {},
  onPay: () => {},
};

export default ClaimStatusCard;

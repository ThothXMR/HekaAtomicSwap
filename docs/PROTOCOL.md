# How ETH/XMR settlement works

The buyer starts with ETH and the seller starts with XMR. The wallet and maker validate the quote, recipient, network, escrow address, amounts, deadlines and cryptographic commitments before proceeding. The key material used by a swap is specific to that swap.

1. The buyer locks ETH in SwapCreator on Ethereum. The Ethereum transaction commits to the designated claimer, the native amount, the two deadlines and the swap secret commitments.
2. The seller locks Monero at a shared address. The spend key for that address combines a piece from each participant. The wallets verify the shared address and the expected Monero deposit and confirmations. The buyer then marks the Ethereum swap ready.
3. The seller claims the ETH with their secret. The Ethereum claim exposes their Monero spend-key piece. The buyer's wallet combines it with its own piece, then sweeps the XMR to its configured recipient. An ETH claim and the spendable Monero payout are separate milestones.
4. If the swap stalls, the buyer can refund ETH in a window the contract permits. When the seller has locked XMR, the buyer's refund reveals the piece the seller needs to recover it. Untouched balances stay with their original wallet. Each on-chain operation has its own network fee and confirmation time.

Ethereum validates its escrow state, caller, deadlines and secret commitments. The wallet and maker process Monero confirmations and use the cross-chain key agreement. Neither chain has a full view of the other chain. The contract has no function for a project operator to release a participant's funds. The per-swap owner field identifies the original ETH depositor.

## Claim and refund windows

The contract computes both deadlines from the creation block timestamp. Before the first deadline, a claim requires the ready stage. From the first deadline until the second, a valid claim can proceed in either open stage. At and after the second deadline, claims fail and the original ETH depositor can refund an open swap. The implementation permits an early refund while pending, including the exact first-deadline timestamp. The wallet's recovery policy leaves a safety margin around the boundary. Review the literal timestamp predicates in `src/SwapCreator.sol` for integration.

Terminal settlement is exclusive. A completed ETH claim cannot be refunded. A completed ETH refund cannot subsequently be claimed. The wallet uses the canonical terminal event and its verified, swap-specific secret to complete the corresponding Monero recovery. Confirmation delays, reorgs, node availability, fees and retained recovery state affect when that finishes. Preserve the recovery journal while any swap is open and keep the original counterpart wallet available until the final payout or refund is confirmed.

## Where to review the rest

The wallet and maker release should link the matching participant source, signer authorization, RPC and chain pinning, recovery journal and backup logic, and test evidence. This repository is the independently reproducible Ethereum contract release. A review of wallet and maker behavior also needs the corresponding off-chain sources and build instructions.

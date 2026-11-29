# Heka Atomic Swap

This release contains the Ethereum escrow used for the Heka ETH/XMR atomic swap, the exact compiler inputs, and instructions for matching the source to both deployments. The Solidity sources reproduce [Athanor's SwapCreator at its pinned upstream revision](https://github.com/athanorlabs/atomic-swap/tree/bd1e502cec0bf89efb88ddaeebdbc7a75f87f0ae/ethereum/contracts). The wallet and maker implement the cross-chain protocol around the escrow.

| Network | Chain ID | SwapCreator |
| --- | ---: | --- |
| Ethereum mainnet | 1 | [`0x63ec48649150b01e015bc65008369ffac845747a`](https://etherscan.io/address/0x63ec48649150b01e015bc65008369ffac845747a#code) |
| Sepolia | 11155111 | [`0x2579b4B3128D7640A1a034beaE0bb1B4dda8dFDb`](https://sepolia.etherscan.io/address/0x2579b4B3128D7640A1a034beaE0bb1B4dda8dFDb#code) |

SwapCreator has no global owner, upgrade proxy, or admin withdrawal. The ETH depositor has authority over that swap's ready and refund operations. Its chosen counterparty is the direct claim recipient. Changing the contract requires a separate deployment at a new address. An existing swap stays pinned to the address where it was funded.

## Check the source and deployment

Run `python3 verify.py source` to compare every local Solidity file to the published Standard JSON input and verify the bundled creation bytes. On Linux x86-64, obtain the [official Solidity 0.8.20 compiler](https://github.com/ethereum/solc-bin/blob/gh-pages/linux-amd64/solc-linux-amd64-v0.8.20%2Bcommit.a1b79de6). Run `python3 verify.py source --solc /path/to/solc` to verify the compiler digest, compile the sources, and check the ABI, creation bytes, and runtime code. The input pins Shanghai, the optimizer at 200 runs and the original metadata settings. Runtime SHA-256 is `a3e3c6aa249139f171fd1df9681be0e045784032963144ed90ec7405112230f8`.

Use a trusted Ethereum RPC that supports the `finalized` block tag. Set `ETH_RPC_URL` locally, then run `python3 verify.py deployment mainnet` or `python3 verify.py deployment sepolia`. This sends only read requests. It checks the chain ID, genesis, exact creation input, zero transaction value, successful canonical finalized receipt and current runtime. An explorer's Similar Match label is separate from this byte-for-byte check. Mainnet explorer Exact Match is pending.

## Review the system

- [Protocol and recovery](docs/PROTOCOL.md) explains the shared Monero address, deadlines and what the wallet verifies.
- [Release evidence](docs/RELEASE-EVIDENCE.md) explains what the current tests establish and what remains for beta.
- [Security reporting](SECURITY.md) describes what to share and how to report privately.
- [Third-party notices](NOTICE.md) records upstream licenses and provenance.

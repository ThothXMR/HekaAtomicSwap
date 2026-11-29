#!/usr/bin/env python3
"""Verify the public escrow release and its pinned deployments."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / "release" / name).read_bytes())


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def verify_source(compiler):
    manifest = load("manifest.json")
    compiler_input = load("standard-input.json")
    template = load("unsigned-deployment.json")
    sources = ROOT / "src"
    local_sources = {
        path.relative_to(sources).as_posix(): path.read_bytes().decode("utf-8")
        for path in sources.rglob("*.sol")
    }
    expected_sources = {
        name: source["content"] for name, source in compiler_input["sources"].items()
    }
    require(local_sources == expected_sources, "Solidity files differ from Standard JSON")
    require(template["value"] == "0x0", "Template deploys with ETH")
    require(sha256(bytes.fromhex(template["data"][2:])) == manifest["creationSha256"],
            "Bundled creation data differs from the release digest")
    print("Source files and bundled creation digest verified.")
    if compiler is None:
        return

    compiler = Path(compiler).resolve()
    require(sha256(compiler.read_bytes()) == manifest["compilerSha256"],
            "Solidity compiler SHA-256 differs from the Linux x86-64 pin")
    result = subprocess.run(
        [str(compiler), "--standard-json"], input=json.dumps(compiler_input).encode(),
        capture_output=True, check=True, timeout=90,
    )
    compiled = json.loads(result.stdout)
    require(not any(item["severity"] == "error" for item in compiled.get("errors", [])),
            "Compilation reported an error")
    filename, contract = manifest["contract"].split(":", 1)
    artifact = compiled["contracts"][filename][contract]
    require("0x" + artifact["evm"]["bytecode"]["object"] == template["data"],
            "Compiled creation data differs from the release")
    runtime = bytes.fromhex(artifact["evm"]["deployedBytecode"]["object"])
    require(len(runtime) == manifest["runtimeBytes"], "Compiled runtime length differs")
    require(sha256(runtime) == manifest["runtimeSha256"], "Compiled runtime digest differs")
    require(artifact["abi"] == load("abi.json"), "Compiled ABI differs from the release")
    print("Pinned compiler, ABI, creation and runtime verified.")


def rpc(endpoint, method, params):
    data = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    request = Request(endpoint, data.encode(), {"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=20) as response:
            reply = json.load(response)
    except OSError:
        raise ValueError(f"RPC request failed for {method}") from None
    require(reply.get("id") == 1 and "result" in reply, f"RPC refused {method}")
    return reply["result"]


def verify_deployment(network):
    endpoint = os.environ.get("ETH_RPC_URL", "")
    require(endpoint.startswith(("https://", "http://")), "Set ETH_RPC_URL for the chosen chain")
    deployment = load("deployments.json")[network]
    chain_id = rpc(endpoint, "eth_chainId", [])
    genesis = rpc(endpoint, "eth_getBlockByNumber", ["0x0", False])
    require(int(chain_id, 16) == deployment["chainId"] and genesis and
            genesis["hash"] == deployment["genesis"], "RPC points at the wrong network")

    transaction_hash = deployment["transaction"]
    transaction = rpc(endpoint, "eth_getTransactionByHash", [transaction_hash])
    receipt = rpc(endpoint, "eth_getTransactionReceipt", [transaction_hash])
    require(transaction and receipt, "Deployment transaction or receipt unavailable")
    require(transaction["hash"] == receipt["transactionHash"] == transaction_hash,
            "Deployment transaction hash differs")
    require(transaction["to"] is None and int(transaction["value"], 16) == 0 and
            transaction["input"] == load("unsigned-deployment.json")["data"],
            "Transaction differs from the unsigned release")
    require(int(receipt["status"], 16) == 1 and
            receipt["contractAddress"].lower() == deployment["address"].lower(),
            "Deployment result differs from the pinned address")
    canonical = rpc(endpoint, "eth_getBlockByNumber", [receipt["blockNumber"], False])
    require(canonical and canonical["hash"] == receipt["blockHash"] == transaction["blockHash"],
            "Deployment block is not canonical")
    final = rpc(endpoint, "eth_getBlockByNumber", ["finalized", False])
    require(final and int(final["number"], 16) >= int(receipt["blockNumber"], 16),
            "Deployment block is not finalized")

    code = rpc(endpoint, "eth_getCode", [deployment["address"], final["number"]])
    manifest = load("manifest.json")
    runtime = bytes.fromhex(code[2:])
    require(len(runtime) == manifest["runtimeBytes"] and
            sha256(runtime) == manifest["runtimeSha256"], "On-chain code differs from the release")
    print(f"{network} finalized deployment verified at {deployment['address']}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    source = modes.add_parser("source")
    source.add_argument("--solc", help="Official pinned Linux x86-64 Solidity compiler")
    deployment = modes.add_parser("deployment")
    deployment.add_argument("network", choices=("mainnet", "sepolia"))
    args = parser.parse_args()
    try:
        if args.mode == "source":
            verify_source(args.solc)
        else:
            verify_deployment(args.network)
    except (ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError) as error:
        if isinstance(error, (OSError, subprocess.SubprocessError)):
            print("A local file or compiler operation failed.", file=sys.stderr)
        else:
            print(f"Verification failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

# abiextract

An ABI file already describes every function and event, but the chain only
sees hashes. abiextract turns the ABI you have into the 4-byte selectors and
32-byte topics that show up in traces and logs. It runs on the Python standard
library alone, so there is nothing to install before you try it.

## Quick start

```console
$ python -m abiextract.cli erc20.abi.json --selectors
0x095ea7b3 approve(address,uint256)
0x70a08231 balanceOf(address)
0x18160ddd totalSupply()
0xa9059cbb transfer(address,uint256)
0x23b872dd transferFrom(address,address,uint256)
```

`--topics` prints event hashes instead, one per line:

```console
$ python -m abiextract.cli erc20.abi.json --topics
0x8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b925 Approval(address,address,uint256)
0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef Transfer(address,address,uint256)
```

## How it works

1. The JSON file is parsed. A bare array is used as is; an object with an `abi`
   (or `result`) key is unwrapped first, which covers build artifacts and RPC
   replies.
2. Each entry becomes a canonical signature. Tuple components are expanded, so
   a `tuple[]` holding `(uint256, address)` reads `fill((uint256,address)[])`.
3. The signature is hashed with Keccak-256. Functions and custom errors keep
   the first four bytes, events keep all thirty-two.

## Options

| Flag | What it does |
| --- | --- |
| `--selectors` | functions and errors, the default |
| `--topics` | events only |
| `--all` | both groups, selectors first |
| `--json` | wrap the results in a JSON envelope |

## JSON output

`--json` prints `{"abi": ..., "entries": [...]}`, and each entry carries
`name`, `type`, `signature` and `hex`. That is easier to join back onto decoded
traces than scraping the text output.

## Exit codes

`0` on success, `2` when the path is missing, the JSON does not parse, or the
document is not an ABI array. Errors go to stderr, so piped stdout stays clean.

## Project layout

- `abiextract/keccak.py` - Keccak-256 permutation and digest
- `abiextract/abi.py` - canonical signatures, selectors, topics, loading
- `abiextract/cli.py` - argument parsing plus text and JSON output
- `tests/test_abi.py` - unit tests for the digest, signatures and CLI

## Running the tests

```console
$ python -m unittest discover -s tests -t . -v
```

## Limits

- Keccak-256 lives in `abiextract/keccak.py`. It is not constant time; it is
  built for hashing signatures, not for secrets.
- `--selectors` also reports `error` entries, because custom errors share the
  same four byte space as functions.
- Constructors, `fallback` and `receive` entries have no signature, so they are
  skipped silently.

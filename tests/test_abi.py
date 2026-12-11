import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from abiextract import cli
from abiextract.abi import AbiError, canonical_signature, canonical_type, collect, selector, topic
from abiextract.keccak import keccak256


TRANSFER_ABI = [
    {
        "type": "function",
        "name": "transfer",
        "inputs": [
            {"name": "to", "type": "address"},
            {"name": "amount", "type": "uint256"},
        ],
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
    },
    {
        "type": "event",
        "name": "Transfer",
        "inputs": [
            {"name": "from", "type": "address", "indexed": True},
            {"name": "to", "type": "address", "indexed": True},
            {"name": "amount", "type": "uint256", "indexed": False},
        ],
        "anonymous": False,
    },
]


class KeccakTest(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual(
            keccak256(b"").hex(),
            "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470",
        )

    def test_long_input_crosses_block_boundary(self):
        digest = keccak256(b"a" * 200)
        self.assertEqual(len(digest), 32)
        self.assertNotEqual(digest, keccak256(b"a" * 199))


class SignatureTest(unittest.TestCase):
    def test_transfer_selector(self):
        self.assertEqual(selector(canonical_signature(TRANSFER_ABI[0])), "0xa9059cbb")

    def test_transfer_topic(self):
        self.assertEqual(
            topic(canonical_signature(TRANSFER_ABI[1])),
            "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
        )

    def test_tuple_components_are_expanded(self):
        entry = {
            "type": "function",
            "name": "fill",
            "inputs": [
                {
                    "type": "tuple[]",
                    "components": [{"type": "uint256"}, {"type": "address"}],
                }
            ],
        }
        self.assertEqual(canonical_signature(entry), "fill((uint256,address)[])")

    def test_missing_type_is_rejected(self):
        with self.assertRaises(AbiError):
            canonical_type({"name": "amount"})


class CollectTest(unittest.TestCase):
    def test_collect_filters_by_kind(self):
        rows = collect(TRANSFER_ABI, ("function",))
        self.assertEqual([row["signature"] for row in rows], ["transfer(address,uint256)"])
        self.assertEqual(rows[0]["hex"], "0xa9059cbb")


class CliTest(unittest.TestCase):
    def run_cli(self, *args):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = cli.main(list(args))
        return code, buffer.getvalue()

    def test_selectors_are_the_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "token.abi.json"
            path.write_text(json.dumps(TRANSFER_ABI), encoding="utf-8")
            code, out = self.run_cli(str(path))
        self.assertEqual(code, 0)
        self.assertIn("0xa9059cbb transfer(address,uint256)", out)

    def test_json_envelope(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "token.abi.json"
            path.write_text(json.dumps({"abi": TRANSFER_ABI}), encoding="utf-8")
            code, out = self.run_cli(str(path), "--all", "--json")
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(len(payload["entries"]), 2)

    def test_missing_file_reports_error(self):
        code, _ = self.run_cli("/nonexistent/token.abi.json")
        self.assertEqual(code, 2)

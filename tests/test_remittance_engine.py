import importlib.util
import unittest
from pathlib import Path

_MODULE_PATH = (
    Path(__file__).resolve().parents[1] / "economy" / "remittance_engine.py"
)
_spec = importlib.util.spec_from_file_location("remittance_engine", _MODULE_PATH)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)

RemittanceEngine = _module.RemittanceEngine
SettlementProofError = _module.SettlementProofError

ENTITY = "entity-1"
TX_ID = "tx-abc-123"


def proof(**overrides):
    base = {"tx_id": TX_ID, "recipient": ENTITY}
    base.update(overrides)
    return base


def bound_verifier(calls=None):
    def verify(entity_id, tx_proof):
        if calls is not None:
            calls.append((entity_id, tx_proof))
        return {"verified": True, "tx_id": TX_ID, "recipient": ENTITY}

    return verify


class EnforceSettlementTests(unittest.TestCase):
    def test_empty_or_missing_proof_fails_closed(self):
        engine = RemittanceEngine(proof_verifier=bound_verifier())
        for bad in (None, "", {}, [], 0, False):
            with self.subTest(tx_proof=bad):
                with self.assertRaises(SettlementProofError):
                    engine.enforce_settlement(ENTITY, bad)

    def test_bare_tx_string_is_not_verification(self):
        engine = RemittanceEngine(proof_verifier=bound_verifier())
        with self.assertRaises(SettlementProofError):
            engine.enforce_settlement(ENTITY, TX_ID)

    def test_no_verifier_never_succeeds_even_if_self_attested(self):
        engine = RemittanceEngine()
        with self.assertRaises(SettlementProofError):
            engine.enforce_settlement(ENTITY, proof(verified=True))

    def test_missing_tx_id_or_recipient_fails(self):
        engine = RemittanceEngine(proof_verifier=bound_verifier())
        for bad in ({"recipient": ENTITY}, {"tx_id": TX_ID},
                    proof(tx_id=""), proof(recipient="  ")):
            with self.subTest(tx_proof=bad):
                with self.assertRaises(SettlementProofError):
                    engine.enforce_settlement(ENTITY, bad)

    def test_recipient_mismatch_fails_before_verifier(self):
        calls = []
        engine = RemittanceEngine(proof_verifier=bound_verifier(calls))
        with self.assertRaises(SettlementProofError):
            engine.enforce_settlement(ENTITY, proof(recipient="someone-else"))
        self.assertEqual(calls, [])

    def test_expected_tx_id_mismatch_fails_before_verifier(self):
        calls = []
        engine = RemittanceEngine(proof_verifier=bound_verifier(calls))
        with self.assertRaises(SettlementProofError):
            engine.enforce_settlement(
                ENTITY, proof(), expected_tx_id="tx-other"
            )
        self.assertEqual(calls, [])

    def test_empty_entity_fails(self):
        engine = RemittanceEngine(proof_verifier=bound_verifier())
        with self.assertRaises(SettlementProofError):
            engine.enforce_settlement("", proof())

    def test_unverified_or_unbound_verifier_results_fail(self):
        results = (
            None,
            False,
            True,  # bare truthy: not bound to tx/recipient
            {},
            {"verified": False, "tx_id": TX_ID, "recipient": ENTITY},
            {"verified": True, "tx_id": "tx-other", "recipient": ENTITY},
            {"verified": True, "tx_id": TX_ID, "recipient": "someone-else"},
            {"verified": True},  # verified but unbound
        )
        for result in results:
            with self.subTest(result=result):
                engine = RemittanceEngine(
                    proof_verifier=lambda _e, _p, r=result: r
                )
                with self.assertRaises(SettlementProofError):
                    engine.enforce_settlement(ENTITY, proof())

    def test_verifier_exception_fails_closed(self):
        def boom(_entity_id, _tx_proof):
            raise RuntimeError("ledger unavailable")

        engine = RemittanceEngine(proof_verifier=boom)
        with self.assertRaises(SettlementProofError):
            engine.enforce_settlement(ENTITY, proof())

    def test_verified_bound_proof_succeeds(self):
        calls = []
        engine = RemittanceEngine(proof_verifier=bound_verifier(calls))
        submitted = proof()
        self.assertIs(
            engine.enforce_settlement(
                ENTITY, submitted, expected_tx_id=TX_ID
            ),
            True,
        )
        self.assertEqual(calls, [(ENTITY, submitted)])

    def test_calculate_toll_unchanged(self):
        results = RemittanceEngine().calculate_toll(1000)
        self.assertEqual(results["Gatekeeper_Total"], 1000.0)
        self.assertEqual(results["Infrastructure_Reserve"], 500.0)
        self.assertAlmostEqual(results["QuickPrompt_Tax"], 16.18)


if __name__ == "__main__":
    unittest.main()

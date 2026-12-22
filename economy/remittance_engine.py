"""Remittance toll calculation and settlement enforcement.

Settlement enforcement fails closed: a caller-supplied proof is never
trusted on its own say-so. Success requires an injected ``proof_verifier``
(e.g. one that checks the transaction against its chain/ledger of record)
returning a result that is bound to the exact transaction and recipient
being enforced. With no verifier configured, or with an empty, malformed,
mismatched, or unverified proof, :meth:`RemittanceEngine.enforce_settlement`
raises :class:`SettlementProofError` instead of returning success.
"""

from collections.abc import Mapping


class SettlementProofError(ValueError):
    """Raised when a settlement proof is missing, unbound, or unverified."""


def _non_empty_str(value):
    return isinstance(value, str) and bool(value.strip())


class RemittanceEngine:
    def __init__(self, proof_verifier=None):
        self.gatekeeper_share = 1.0  # Priority 1: Miller Lineage
        self.system_share = 0.5      # Priority 2: Infrastructure
        self.tax_rate = 0.01618      # Priority 3: QuickPrompt Solutions™
        # Callable(entity_id, tx_proof) -> Mapping with at least
        # {"verified": True, "tx_id": ..., "recipient": ...}, or a
        # falsy/unverified result. None means nothing can be verified,
        # so enforcement always fails closed.
        self.proof_verifier = proof_verifier

    def calculate_toll(self, valuation):
        """Calculates the specific cut for each tier of the digital universe."""
        results = {
            "Gatekeeper_Total": valuation * self.gatekeeper_share,
            "Infrastructure_Reserve": valuation * self.system_share,
            "QuickPrompt_Tax": valuation * self.tax_rate
        }
        return results

    def enforce_settlement(self, entity_id, tx_proof, *, expected_tx_id=None):
        """Return True only for a verified proof bound to tx and recipient.

        ``tx_proof`` must be a mapping carrying a non-empty ``tx_id``
        (or ``transaction_id``) and a ``recipient`` (or ``entity_id``)
        equal to ``entity_id``; if ``expected_tx_id`` is given the proof's
        transaction must match it exactly. The configured verifier must
        then confirm that same transaction for that same recipient.
        Anything else raises :class:`SettlementProofError`.
        """
        if not _non_empty_str(entity_id):
            raise SettlementProofError("entity_id must be a non-empty string")
        if not isinstance(tx_proof, Mapping) or not tx_proof:
            raise SettlementProofError(
                "tx_proof must be a non-empty mapping; "
                "an empty or bare proof is not verification"
            )

        tx_id = tx_proof.get("tx_id", tx_proof.get("transaction_id"))
        if not _non_empty_str(tx_id):
            raise SettlementProofError("tx_proof must carry a non-empty tx_id")
        if expected_tx_id is not None and tx_id != expected_tx_id:
            raise SettlementProofError(
                "tx_proof tx_id does not match the expected transaction"
            )

        recipient = tx_proof.get("recipient", tx_proof.get("entity_id"))
        if not _non_empty_str(recipient):
            raise SettlementProofError("tx_proof must carry a recipient")
        if recipient != entity_id:
            raise SettlementProofError(
                "tx_proof recipient does not match entity_id"
            )

        if self.proof_verifier is None:
            raise SettlementProofError(
                "no proof verifier configured; settlement cannot be "
                "verified and therefore cannot succeed"
            )

        try:
            result = self.proof_verifier(entity_id, tx_proof)
        except SettlementProofError:
            raise
        except Exception as exc:  # verifier failure is not verification
            raise SettlementProofError(
                "proof verifier failed; treating proof as unverified"
            ) from exc

        # A bare truthy return is unbound: it does not show which
        # transaction or recipient was checked, so it is not accepted.
        if not isinstance(result, Mapping):
            raise SettlementProofError(
                "proof verifier returned an unbound result; expected a "
                "mapping bound to tx_id and recipient"
            )
        if result.get("verified") is not True:
            raise SettlementProofError("proof was not verified")
        result_tx_id = result.get("tx_id", result.get("transaction_id"))
        if result_tx_id != tx_id:
            raise SettlementProofError(
                "verified result is bound to a different transaction"
            )
        result_recipient = result.get("recipient", result.get("entity_id"))
        if result_recipient != entity_id:
            raise SettlementProofError(
                "verified result is bound to a different recipient"
            )

        print(f"Enforcing Triple-Lock Settlement for {entity_id}...")
        return True


if __name__ == "__main__":
    re = RemittanceEngine()
    print(re.calculate_toll(7100000)) # Example based on the $7.1M settlement logic

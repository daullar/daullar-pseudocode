"""Reproducible settlement scenarios with fictional accounts and zero real funds."""

from .basket import ASSETS, DEMO_BASKET
from .settlement import AtomicBasket, FinalReceipt, SettlementLab


def settlement_demo():
    denomination = AtomicBasket(DEMO_BASKET, 18, dict.fromkeys(ASSETS, 18))
    lot = denomination.lot_atoms
    lab = SettlementLab(denomination, ("holder-a", "holder-b"))
    frames = {}

    lab.open_order("creation", "create", "holder-a", 12 * lot)
    lab.submit("creation")
    frames["creation_waits_for_finality"] = lab.snapshot()
    lab.apply_receipt(FinalReceipt("receipt-1", "creation", "create", "holder-a", True,
                                   "delivered", denomination.delivery(12 * lot)))
    lab.transfer("transfer", "holder-a", "holder-b", 6 * lot)
    frames["confirmed_creation_and_transfer"] = lab.snapshot()

    lab.open_order("outage", "redeem", "holder-b", 2 * lot)
    lab.set_unavailable(("miners",))
    try:
        lab.submit("outage")
    except ValueError as error:
        frames["mining_leg_unavailable"] = {"reason": str(error), **lab.snapshot(),
                                            "holder_b_spendable_atoms": lab.spendable_atoms("holder-b")}
    lab.cancel("outage", "holder-b")
    lab.set_unavailable(())
    lab.open_order("redemption", "redeem", "holder-b", 3 * lot)
    lab.submit("redemption")
    lab.apply_receipt(FinalReceipt("receipt-2", "redemption", "redeem", "holder-b", True,
                                   "delivered", denomination.delivery(3 * lot)))
    remaining = denomination.delivery(9 * lot)
    frames["confirmed_redemption"] = {
        **lab.snapshot(),
        "inventory_differences": lab.reconcile(remaining),
    }

    lab.open_order("contradiction", "redeem", "holder-b", 2 * lot)
    lab.submit("contradiction")
    partial = denomination.delivery(2 * lot) | {"miners": 0}
    lab.apply_receipt(FinalReceipt("receipt-3", "contradiction", "redeem", "holder-b", True,
                                   "delivered", partial))
    observed = {asset: remaining[asset] - partial[asset] for asset in ASSETS}
    differences = lab.reconcile(observed)
    frames["partial_receipt_incident"] = {
        **lab.snapshot(),
        "holder_b_unlocked_atoms": lab.spendable_atoms("holder-b"),
        "inventory_differences": differences,
    }
    return {"dau_lot_atoms": lot, "constituent_atoms_per_lot": denomination.delivery(lot),
            "scenarios": frames}

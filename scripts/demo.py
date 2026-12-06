import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.marketplace_mail import BuyerUpdate, InfraiClient, OrderHandoff, SellerAsset, handoff_order


def main() -> None:
    recipient = os.environ.get("DEMO_RECIPIENT")
    if not recipient:
        raise ValueError("DEMO_RECIPIENT is required")
    order = OrderHandoff(
        order_id="order-1042",
        asset=SellerAsset("seller-7", "Handmade mug", "https://market.example/assets/mug-1042"),
        update=BuyerUpdate(recipient, "Your marketplace order", "The seller has handed off your order."),
    )
    result = handoff_order(order, InfraiClient())
    print(json.dumps(result.__dict__, sort_keys=True))


if __name__ == "__main__":
    main()

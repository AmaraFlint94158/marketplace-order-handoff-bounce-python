from src.marketplace_mail import BuyerUpdate, OrderHandoff, SellerAsset, handoff_order


class FakeClient:
    def __init__(self, suppressed):
        self.suppressed = suppressed
        self.checked = []
        self.sent = []

    def suppression_check(self, email):
        self.checked.append(email)
        return {"suppressed": self.suppressed}

    def send_email(self, to, subject, body):
        self.sent.append((to, subject, body))
        return {"message_id": "msg-1042"}


def make_order():
    return OrderHandoff(
        "order-1042",
        SellerAsset("seller-7", "Handmade mug", "https://market.example/assets/mug-1042"),
        BuyerUpdate("buyer@example.com", "Your marketplace order", "The seller handed off your order."),
    )


def test_hard_bounce_keeps_order_handoff_but_skips_buyer_email():
    client = FakeClient(suppressed=True)

    result = handoff_order(make_order(), client)

    assert result.status == "buyer_update_suppressed"
    assert client.checked == ["buyer@example.com"]
    assert client.sent == []


def test_clear_buyer_is_sent_and_message_id_is_returned():
    client = FakeClient(suppressed=False)

    result = handoff_order(make_order(), client)

    assert result.status == "buyer_update_sent"
    assert result.message_id == "msg-1042"
    assert len(client.sent) == 1


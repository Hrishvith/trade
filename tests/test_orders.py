from bot.orders import build_order_request, format_order_response


def test_build_order_market():
    req = build_order_request(
        symbol="BTCUSDT",
        side="buy",
        order_type="market",
        quantity=0.01,
    )

    assert req.symbol == "BTCUSDT"
    assert req.side == "BUY"
    assert req.order_type == "MARKET"


def test_format_order_response():
    response = {
        "orderId": 123,
        "status": "NEW",
        "executedQty": "0",
        "avgPrice": "0",
        "origQty": "0.01",
        "type": "MARKET",
        "side": "BUY",
        "symbol": "BTCUSDT",
    }

    out = format_order_response(response)
    assert "Order ID" in out
    assert "Symbol" in out

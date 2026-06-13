import pytest

from bot import validators


def test_validate_symbol_ok():
    assert validators.validate_symbol("btcusdt") == "BTCUSDT"


def test_validate_symbol_invalid():
    with pytest.raises(ValueError):
        validators.validate_symbol("")


def test_validate_side():
    assert validators.validate_side("buy") == "BUY"
    with pytest.raises(ValueError):
        validators.validate_side("hold")


def test_validate_order_type():
    assert validators.validate_order_type("market") == "MARKET"
    with pytest.raises(ValueError):
        validators.validate_order_type("unknown")


def test_validate_quantity():
    assert validators.validate_quantity("0.1") == pytest.approx(0.1)
    with pytest.raises(ValueError):
        validators.validate_quantity(0)


def test_validate_price_and_tif():
    assert validators.validate_price(None, "MARKET") is None
    assert validators.validate_price("100", "LIMIT") == 100.0
    assert validators.validate_time_in_force(None, "LIMIT") == "GTC"


def test_validate_stop_price():
    assert validators.validate_stop_price(None, "MARKET") is None
    with pytest.raises(ValueError):
        validators.validate_stop_price(None, "STOP_MARKET")

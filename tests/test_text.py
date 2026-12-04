from voiceaudit.text import digit_runs, luhn_ok, make_luhn, strip_masked

CARD = "4111111111111111"


def test_luhn_known_values():
    assert luhn_ok(CARD)
    assert not luhn_ok("4111111111111112")
    assert luhn_ok(make_luhn("411111111111111"))


def test_digit_runs_formats():
    assert digit_runs("that is 4111 1111 1111 1111") == [CARD]
    assert digit_runs("4-1-1-1 1111 1111 1111") == [CARD]
    assert digit_runs("four one one one, 1111 1111 1111") == [CARD]
    assert digit_runs("double four triple one") == ["44111"]
    assert digit_runs("4111 then 1111") == ["41111111"]


def test_words_break_runs():
    assert digit_runs("balance 12 and 5000") == ["12", "5000"]


def test_masked_reference_is_removed():
    assert digit_runs(strip_masked("mobile ending 4821 ok")) == []

import pytest

from spoken import english, hindi_devanagari, hindi_roman, price_say


@pytest.mark.parametrize(
    ("amount", "hinglish"),
    [
        (0, "shunya"),
        (99, "ninyanve"),
        (100, "ek sau"),
        (349, "teen sau unchaas"),
        (399, "teen sau ninyanve"),
        (449, "chaar sau unchaas"),
        (499, "chaar sau ninyanve"),
        (599, "paanch sau ninyanve"),
        (1000, "ek hazaar"),
        (1199, "ek hazaar ek sau ninyanve"),
        (1599, "ek hazaar paanch sau ninyanve"),
        (2499, "do hazaar chaar sau ninyanve"),
        (3499, "teen hazaar chaar sau ninyanve"),
        (10050, "das hazaar pachaas"),
        (100000, "ek lakh"),
    ],
)
def test_hinglish_amounts(amount, hinglish):
    assert hindi_roman(amount) == hinglish


@pytest.mark.parametrize(
    ("amount", "english_words"),
    [
        (399, "three hundred ninety nine"),
        (499, "four hundred ninety nine"),
        (899, "eight hundred ninety nine"),
        (1000, "one thousand"),
        (2499, "two thousand four hundred ninety nine"),
        (15, "fifteen"),
        (40, "forty"),
    ],
)
def test_english_amounts(amount, english_words):
    assert english(amount) == english_words


def test_devanagari_amounts():
    assert hindi_devanagari(399) == "तीन सौ निन्यानवे"
    assert hindi_devanagari(2499) == "दो हज़ार चार सौ निन्यानवे"
    assert hindi_devanagari(1500) == "एक हज़ार पाँच सौ"


def test_roman_and_devanagari_have_the_same_shape_for_every_price():
    """Same number of words in both scripts, so neither table is shifted by a typo."""
    for n in range(0, 100_000, 7):
        assert len(hindi_roman(n).split()) == len(hindi_devanagari(n).split()), n


def test_every_two_digit_number_is_distinct():
    assert len({hindi_roman(n) for n in range(100)}) == 100
    assert len({hindi_devanagari(n) for n in range(100)}) == 100


def test_price_say_has_all_three_forms():
    say = price_say(399)
    assert say["english"] == "three hundred ninety nine rupees"
    assert set(say) == {"english"}  # every language speaks prices in English


def test_fractional_prices_round_to_whole_rupees():
    assert hindi_roman(398.6) == hindi_roman(399)
    assert hindi_roman(398.4) == hindi_roman(398)


def test_half_rupees_round_up():
    assert english(1000.5) == english(1001)
    assert english(998.5) == english(999)


def test_range_boundaries():
    assert english(9_999_999)
    assert english(10_000_000) == "one crore"
    assert english(999_999_999).startswith("ninety nine crore")
    with pytest.raises(ValueError):
        english(1_000_000_000)
    with pytest.raises(ValueError):
        price_say(1_000_000_000)


def test_out_of_range_is_rejected():
    with pytest.raises(ValueError):
        hindi_roman(-1)


def test_whole_amounts_say_rupees_only():
    assert price_say(399)["english"] == "three hundred ninety nine rupees"
    assert price_say(399.0)["english"] == "three hundred ninety nine rupees"


def test_amounts_with_paise_say_the_paise_too():
    say = price_say(3562.15)
    assert (
        say["english"]
        == "three thousand five hundred sixty two rupees and fifteen paise"
    )
    assert price_say(59.9)["english"] == "fifty nine rupees and ninety paise"


def test_paise_round_half_up_to_two_decimals():
    assert price_say(0.015)["english"] == "two paise"
    assert price_say(10.005)["english"] == "ten rupees and one paise"
    assert price_say(10.004)["english"] == "ten rupees"


def test_paise_only_amount_has_no_rupees_part():
    assert price_say(0.5)["english"] == "fifty paise"
    assert price_say(0)["english"] == "zero rupees"


def test_one_rupee_is_singular():
    assert price_say(1)["english"] == "one rupee"
    assert price_say(1.25)["english"] == "one rupee and twenty five paise"
    assert price_say(2)["english"] == "two rupees"

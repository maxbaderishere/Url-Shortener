import re

from src.slug_generator import ALPHABET, SLUG_LENGHT, generate_random_slug


def test_slug_lenght():
    assert len(generate_random_slug()) == SLUG_LENGHT

def test_all_slug_symbols_in_alphabet():
    slug = generate_random_slug()
    for symbol in slug:
        assert symbol in ALPHABET

def test_all_alphabet_symbols_unique():
    assert len(set(ALPHABET)) == len(ALPHABET)

def test_alphabet_is_latin_letters_and_digits():
    assert re.fullmatch("[a-zA-Z0-9]{62}", ALPHABET)

def test_slug_difference():
    assert len({generate_random_slug() for _ in range(1000)}) == 1000


def test_slug_is_built_from_choice_results(mocker):
    fake_choice = mocker.patch("src.slug_generator.choice", side_effect="aB3xY9")

    slug = generate_random_slug()

    assert slug == "aB3xY9"
    assert fake_choice.call_count == 6
    fake_choice.assert_called_with(ALPHABET)

from secrets import choice
from string import ascii_letters, digits

ALPHABET = ascii_letters + digits
SLUG_LENGHT = 6

def generate_random_slug() -> str:
    slug = ""
    for _ in range(SLUG_LENGHT):
        slug += choice(ALPHABET)
    return slug

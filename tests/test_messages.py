import string

from messages import EN, JA


def fields(text):
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def test_languages_have_the_same_messages():
    assert EN.keys() == JA.keys()
    for key in EN:
        assert fields(EN[key]) == fields(JA[key]), key


def test_descriptions_fit_discord_limit():
    for texts in (EN, JA):
        assert all(len(v) <= 100 for k, v in texts.items() if k.startswith(("cmd_", "opt_")))

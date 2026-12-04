"""4 Dec: a short-form skill gets its long name from the project's own labelled abbreviation pairs; nothing else does."""
from app.services.skill_names import long_name


def test_short_forms_get_their_long_name():
    assert long_name("DNS") == "Domain Name System"
    assert long_name("AWS") == "Amazon Web Services"


def test_other_names_get_none():
    for name in ["DNS Management", "Git", "Hardware Troubleshooting", "dns", "IT", "", None]:
        assert long_name(name) is None, name

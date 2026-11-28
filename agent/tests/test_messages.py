"""The sample messages: contacts, scam warning, links, sending."""

import pytest

from tools.messages import MessageStore, is_scam, without_links


@pytest.mark.parametrize(
    ("said", "contact"),
    [("Beti", "Beti"), ("meri beti", "Beti"), ("बेटी", "Beti"), ("daughter", "Beti"),
     ("Rahul", "Rahul"), ("राहुल", "Rahul"), ("bank", "Bank Alert"), ("बैंक", "Bank Alert")],
)
def test_contacts_are_found_by_the_names_people_say(said, contact):
    assert MessageStore.load().find(said) == contact


@pytest.mark.parametrize("said", ["", "Sunita", "bet", "my"])
def test_an_unknown_contact_is_not_guessed(said):
    assert MessageStore.load().find(said) is None


def test_the_sample_data_has_exactly_the_scam_flagged():
    store = MessageStore.load()
    assert {name: is_scam(store.latest(name)) for name in store.names} == {
        "Beti": False, "Rahul": False, "Bank Alert": True,
    }


@pytest.mark.parametrize(
    "text",
    ["Share your OTP now", "KYC update karein", "Police case registered", "You won a lottery",
     "Your account is blocked", "अपना ओटीपी बताइए", "आपका खाता ब्लॉक हो गया"],
)
def test_scam_words(text):
    assert is_scam(text)


def test_ordinary_words_are_not_a_scam():
    assert not is_scam("Papa, khana kha liya? Photocopy le aana.")


def test_links_are_not_read_out():
    assert without_links("Click http://bad.example/x?a=1 now") == "Click link now"
    assert without_links("Visit www.bad.example today") == "Visit link today"
    assert without_links("bad.com/verify par jaiye") == "link par jaiye"


def test_a_sent_reply_is_added_and_the_latest_incoming_message_stays():
    store = MessageStore.load()
    before = store.latest("Beti")
    store.send("Beti", "Haan beta")
    assert store.thread("Beti")[-1] == {"from": "you", "text": "Haan beta"}
    assert store.latest("Beti") == before
    assert MessageStore.load().thread("Beti")[-1]["from"] == "them"  # each call starts afresh

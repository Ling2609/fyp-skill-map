"""The relation model is only used when its own labels say which column is SATISFIES (4 Dec audit). The three older
model folders are labelled LABEL_0..2; set by mistake in RELATION_MODEL_DIR, they would be read at the wrong column
without any warning, so they are refused and the cosine rule is used instead."""
from types import SimpleNamespace

from app.services.skill_relation import SATISFIES, _satisfies_index


def _model(labels):
    return SimpleNamespace(config=SimpleNamespace(id2label=labels))


def test_the_trained_label_order_is_accepted():
    assert _satisfies_index(_model({0: "SATISFIES", 1: "RELATED", 2: "NOT"})) == SATISFIES


def test_unnamed_labels_are_refused():
    assert _satisfies_index(_model({"0": "LABEL_0", "1": "LABEL_1", "2": "LABEL_2"})) is None


def test_another_order_is_found_so_the_load_check_can_refuse_it():
    assert _satisfies_index(_model({0: "NOT", 1: "SATISFIES", 2: "RELATED"})) == 1

import pytest

from alphaceiling.corpora import AMBIGUOUS, EMOTIONS, GROUPS5, GROUP_OF, NEGATIVE, POSITIVE, _collapse


def test_every_emotion_has_a_group():
    assert set(GROUP_OF) == set(EMOTIONS)
    assert set(GROUP_OF.values()) <= set(GROUPS5)


def test_groups_partition_the_28():
    named = POSITIVE | NEGATIVE | AMBIGUOUS | {"neutral"}
    assert named == set(EMOTIONS)
    assert not (POSITIVE & NEGATIVE) and not (POSITIVE & AMBIGUOUS) and not (NEGATIVE & AMBIGUOUS)


@pytest.mark.parametrize("labels,expected", [
    ([], "Neutral"),
    (["joy"], "Positive"),
    (["anger", "fear"], "Negative"),      # same group -> that group, not Mixed
    (["confusion", "surprise"], "Ambiguous"),
    (["joy", "anger"], "Mixed"),          # cross-group -> Mixed
    (["anger", "sadness", "joy"], "Mixed"),
])
def test_collapse(labels, expected):
    assert _collapse(labels) == expected

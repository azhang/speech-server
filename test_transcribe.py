import numpy as np

from transcribe import merge_extra, timed_pieces, turns


def seg(text, *words):
    return {"text": text, "start": 0.0, "end": 9.0, "words": [{"word": w, "start": s, "end": e} for w, s, e in words]}


# 1 s frames: speaker B, silence, speaker A, both with A louder, B
PROBS = np.array([[0.0, 0.9], [0.1, 0.1], [0.9, 0.0], [0.9, 0.6], [0.0, 0.9]])
TALK = seg("Hi there. Yes so (oh) bye.", ("Hi", 0, 1), ("there.", 1, 2), ("Yes", 2, 2), ("so", 3, 4), ("bye.", 4, 5))


def test_words_go_to_the_most_active_speaker():
    assert turns([TALK], PROBS, 1.0) == [(0, 1, "Hi there."), (2, 2, "Yes so (oh)"), (4, 1, "bye.")]


def test_no_text_is_lost():
    for segment in (TALK, seg("你好吗", ("你", 0, 1), ("好", 1, 2)), seg("no times")):
        assert "".join(text for text, _, _ in timed_pieces(segment)) == segment["text"]


def test_segments_join_and_empty_ones_disappear():
    two = [seg("One.", ("One.", 0, 1)), seg("Two.", ("Two.", 4, 5))]
    assert turns(two, PROBS, 1.0) == [(0, 1, "One. Two.")]
    assert turns([seg("")], PROBS, 1.0) == []


def test_word_after_the_last_frame():
    assert turns([seg("Past the end.", ("Past", 50, 51))], PROBS, 1.0) == [(50, 1, "Past the end.")]


def test_split_speaker_is_folded_back():
    # Slot 2 is slot 0 again: they get mixed up with each other, never with slot 1. Slot 3 is unused.
    split = np.array([[0.9, 0, 0.1, 0], [0.9, 0, 0.1, 0], [0, 0.9, 0, 0], [0, 0.9, 0, 0], [0.2, 0, 0.9, 0]])
    assert merge_extra(split, 2).argmax(axis=1).tolist() == [0, 0, 1, 1, 0]
    assert (merge_extra(split, 3) == split).all()
    assert (merge_extra(split, 1).max(axis=1) >= 0.5).all()

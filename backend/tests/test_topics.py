"""Test the topics of the rounds and who learns them."""

import re

import pytest
from tests import match_tools

from src.config import rules
from src.config import topics as topic_list
from src.io.schemas import actions
from src.io.schemas import events
from src.io.schemas import views
from src.transforms import match_engine
from src.transforms import match_state
from src.transforms import player_events
from src.transforms import player_view
from src.transforms import topics


def _find_round(
    match: match_state.Match, is_different: bool
) -> match_state.Match:
    """Go to the first round whose topics are different, or the same.

    Args:
        match: First state of a match.
        is_different: What to look for.

    Returns:
        The state when the topic is asked.
    """
    for number, topic in enumerate(match.topics, 1):
        if (topic.group != topic.impostor) == is_different:
            return match_tools.skip_to(match, "topic", number)
    raise AssertionError("no such round")


def _look(
    match: match_state.Match, character_id: str, is_ai: bool = False
) -> views.PlayerView:
    """Look at a match through a character.

    Args:
        match: State of the match.
        character_id: The character.
        is_ai: Whether the AI looks.

    Returns:
        The view.
    """
    viewer = match_state.Participant(character_id, is_ai)
    return player_view.build_view(match, viewer)


def test_every_topic_is_different_and_has_enough_words() -> None:
    assert len(topic_list.BY_ID) == 2 * len(topic_list.PAIRS)
    found = list(topic_list.BY_ID.values())
    assert len({t.es for t in found} | {t.en for t in found}) == 2 * len(found)
    for topic in found:
        assert re.fullmatch(r"[a-z_]+", topic.id)
        assert topic.es.startswith("¿Quién ") and topic.es.endswith("?")
        assert topic.en.startswith("Who ") and topic.en.endswith("?")


@pytest.mark.parametrize(
    ("players", "ais", "different"), [(6, 1, 3), (5, 0, 2), (4, 1, 0)]
)
def test_the_impostor_gets_another_topic_in_some_rounds(
    players: int, ais: int, different: int
) -> None:
    pairs = [{one.id, two.id} for one, two in topic_list.PAIRS]
    places = set()
    for seed in range(30):
        match = match_tools.create_match(players, ais, str(seed))
        assert len(match.topics) == match.limits.rounds
        other = [i for i, t in enumerate(match.topics) if t.group != t.impostor]
        assert len(other) == different
        assert all(
            {match.topics[i].group, match.topics[i].impostor} in pairs
            for i in other
        )
        places.add(tuple(other))
        assert _look(match, match.characters[0].id).other_topics == different
    assert len(places) > 1 or not different


def test_a_rematch_does_not_repeat_a_topic_until_the_list_ends() -> None:
    limits = rules.get_match_rules(6, 1)
    used: frozenset[str] = frozenset()
    seen: list[str] = []
    for number in range(len(topic_list.PAIRS) // limits.rounds):
        chosen = topics.choose_topics(limits, str(number), used)
        seen += [topic.group for topic in chosen]
        used = topics.remember_topics(used, chosen)
    assert len(set(seen)) == len(topic_list.PAIRS)
    again = topics.choose_topics(limits, "again", used)
    assert len(again) == limits.rounds
    assert len(topics.remember_topics(used, again)) == limits.rounds


def test_only_the_impostor_knows_that_the_topic_is_different() -> None:
    match = _find_round(match_tools.create_match(6, 0), is_different=True)
    topic = match.topics[match.round - 1]
    impostor = match_tools.get_impostor(match).id
    for character in match.characters:
        own = _look(match, character.id).own
        is_impostor = character.id == impostor
        assert own.topic == (topic.impostor if is_impostor else topic.group)
        assert own.has_other_topic == is_impostor
        assert own.both_topics is None
    same = _find_round(match_tools.create_match(6, 0), is_different=False)
    own = _look(same, impostor).own
    assert (own.topic, own.has_other_topic) == (
        same.topics[same.round - 1].group,
        False,
    )


def test_the_answers_are_shown_together_when_the_time_ends() -> None:
    match = match_tools.skip_to(match_tools.create_match(6, 0), "topic")
    one, two, *others = (c.id for c in match.characters)
    match = match_tools.act(match, one, actions.AnswerTopic(id="a", named=two))
    before = match
    match = match_tools.act(
        match, one, actions.AnswerTopic(id="a", named=others[0])
    )
    viewer = match_state.Participant(two)
    assert not player_events.build_events(before, [match], viewer, 1, 1)
    assert _look(match, one).own.topic_answer == others[0]
    assert _look(match, two).answers == ()
    outcome = match_engine.advance(match, match.phase_ends_at_ms)
    sent = player_events.build_events(match, outcome.steps, viewer, 1, 1)
    shown = next(e for e in sent if isinstance(e, events.AnswersShown))
    assert {a.character: a.named for a in shown.answers} == {
        one: others[0],
        two: None,
        **dict.fromkeys(others),
    }


def test_nobody_names_themselves_or_answers_late() -> None:
    match = match_tools.skip_to(match_tools.create_match(6, 0), "topic")
    one, two, *_ = (c.id for c in match.characters)
    who = match_state.Participant(one)
    for named in (one, "nobody"):
        answer = actions.AnswerTopic(id="a", named=named)
        outcome = match_engine.apply(match, who, answer, match.now_ms)
        assert outcome.rejection == "not_allowed"
    late = match_engine.apply(
        match,
        who,
        actions.AnswerTopic(id="a", named=two),
        match.phase_ends_at_ms,
    )
    assert late.rejection == "wrong_phase"


def test_the_replaced_person_sees_the_answer_of_the_ai() -> None:
    match = _find_round(match_tools.create_match(6, 1), is_different=True)
    ai = next(c.id for c in match.characters if c.is_ai)
    named = next(c.id for c in match.characters if c.id != ai)
    answer = actions.AnswerTopic(id="a", named=named)
    person = match_state.Participant(ai)
    outcome = match_engine.apply(match, person, answer, match.now_ms)
    assert outcome.rejection == "not_allowed"
    match = match_tools.act(match, ai, answer)
    own = _look(match, ai).own
    assert own.topic == match.topics[match.round - 1].group
    assert (own.topic_answer, own.both_topics) == (named, None)


def test_whoever_is_out_sees_both_topics() -> None:
    match = match_tools.skip_to(match_tools.create_match(6, 0), "map", 2)
    impostor = match_tools.get_impostor(match).id
    victim = match_tools.list_crew(match)[0].id
    match = match_tools.send(match, {impostor: "kitchen", victim: "kitchen"})
    match = match_tools.act(
        match, impostor, actions.Eliminate(id="a", target=victim)
    )
    assert _look(match, victim).own.both_topics is None
    match = match_tools.skip_to(match, "topic")
    topic = match.topics[match.round - 1]
    own = _look(match, victim).own
    assert own.both_topics == views.BothTopics(
        group=topic.group, impostor=topic.impostor
    )
    assert own.topic is None
    # Let the others name them.
    match_tools.act(match, impostor, actions.AnswerTopic(id="a", named=victim))


def test_the_end_reveals_the_topics_and_the_answer_of_the_impostor() -> None:
    match = match_tools.skip_to(match_tools.create_match(6, 0), "topic")
    impostor = match_tools.get_impostor(match).id
    named = match_tools.list_crew(match)[0].id
    match = match_tools.act(
        match, impostor, actions.AnswerTopic(id="a", named=named)
    )
    match = match_tools.skip_to(match, "reveal")
    viewer = match_state.Participant(named)
    ended = player_events.build_snapshot(match, viewer, 1, 1)[-1]
    assert isinstance(ended, events.MatchEnded)
    assert [(t.round, t.group, t.impostor) for t in ended.topics] == [
        (i, t.group, t.impostor) for i, t in enumerate(match.topics, 1)
    ]
    assert [t.named for t in ended.topics] == [named, None, None]


def test_the_chat_returns_a_message_that_copies_the_own_topic() -> None:
    match = _find_round(match_tools.create_match(6, 0), is_different=True)
    match = match_tools.skip_to(match, "meeting")
    impostor = match_tools.get_impostor(match).id
    crew = match_tools.list_crew(match)[0].id
    topic = topic_list.BY_ID[match.topics[match.round - 1].group]
    for text in (topic.es, topic.en.upper(), f"jaja {topic.es[1:-1]} no?"):
        talk = actions.Talk(id="a", text=text)
        outcome = match_engine.apply(
            match, match_state.Participant(crew), talk, match.now_ms
        )
        assert outcome.rejection == "quotes_topic"
        # Accept it: the impostor would learn that the guess is right.
        match_tools.act(match, impostor, talk)
    match_tools.act(
        match, crew, actions.Talk(id="a", text="se le olvida jaja")
    )


def test_a_match_saved_without_topics_goes_on() -> None:
    match = match_tools.create_match(6, 1)
    data = match_state.write_match(match)
    for name in ("topics", "topic_records"):
        del data[name]
    old = match_state.read_match(data)
    assert match_engine.advance(old, old.phase_ends_at_ms).match.phase == (
        "meeting"
    )

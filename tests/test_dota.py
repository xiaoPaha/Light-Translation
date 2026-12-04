from __future__ import annotations

from lighttranslation.translate.dota import (
    DotaTranslation,
    prepare,
    translate_lines,
)


class FakeEngine:
    def __init__(self) -> None:
        self.calls: list[tuple[list[str], list[str], str]] = []

    def translate(self, texts, source, target):
        return [f"译:{text}" for text in texts]

    def translate_mixed(self, texts, sources, target):
        self.calls.append((list(texts), list(sources), target))
        return [f"译:{text}" for text in texts]


def test_terms_are_translated_without_nmt():
    assert prepare("gg").direct == "打得不错"
    assert prepare("b").direct == "撤"
    assert prepare("cyka blyat").direct == "婊子 操"


def test_channel_and_speaker_prefix_are_preserved():
    prepared = prepare("[All] Player: b")
    assert prepared.prefix == "[All] Player: "
    assert prepared.direct == "[All] Player: 撤"

    prepared = prepare("Player: cm missing")
    assert prepared.prefix == "Player: "
    assert prepared.direct == "Player: 水晶室女 敌人不见了"


def test_hero_and_item_names_are_replaced_before_nmt():
    prepared = prepare("why pick cm")
    assert prepared.needs_nmt is True
    assert "水晶室女" in prepared.expanded
    assert "cm" not in prepared.expanded


def test_i_am_does_not_become_anti_mage():
    prepared = prepare("i am noob")
    assert "敌法师" not in prepared.expanded
    assert "菜鸟" in prepared.expanded


def test_kill_feed_and_system_messages():
    assert prepare("A killed B").direct == "A 击杀了 B"
    assert prepare("B was killed by A").direct == "B 被 A 击杀"
    assert prepare("Game is paused").direct == "游戏已暂停"
    assert prepare("Player disconnected").direct == "Player 掉线了"


def test_ambiguous_abbreviations_have_notes():
    assert "先知" in prepare("np").note or "no problem" in prepare("np").note
    assert "暗影萨满" in prepare("ss").note


def test_translate_lines_uses_engine_for_natural_language():
    engine = FakeEngine()
    result = translate_lines(["Player: why pick cm", "gg"], "auto", "zh", engine)
    assert isinstance(result, DotaTranslation)
    assert result.translations[0].startswith("Player: 译:")
    assert result.translations[1] == "打得不错"
    assert engine.calls[0][1] == ["en"]


def test_non_chinese_target_falls_back_to_nmt():
    engine = FakeEngine()
    result = translate_lines(["gg"], "en", "ru", engine)
    assert result.translations == ["译:gg"]

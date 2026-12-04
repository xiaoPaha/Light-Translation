from __future__ import annotations

from lighttranslation.translate.glossary import apply_post_edits


def test_glossary_fixes_health_and_mana():
    assert apply_post_edits("卫生 100 / 马纳 50", "Health 100 / Mana 50", "zh") == "生命值 100 / 法力值 50"


def test_glossary_only_applies_when_source_contains_term():
    # Without "health" in the source line, 卫生 must be left alone.
    assert apply_post_edits("卫生很重要", "Hygiene matters", "zh") == "卫生很重要"


def test_glossary_fixes_critical_strike_variants():
    assert apply_post_edits("关键罢工 20%", "Critical Strike 20%", "zh") == "暴击 20%"
    assert apply_post_edits("生命被盗 5%", "Life Steal 5%", "zh") == "吸血 5%"


def test_glossary_ignores_other_targets():
    assert apply_post_edits("卫生 100", "Health 100", "en") == "卫生 100"

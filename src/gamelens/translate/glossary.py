"""Small, curated post-editing table for common game-UI mistranslations.

NLLB is trained on general text: short UI strings such as "Health 100" are often
translated with the literal meaning ("卫生" = hygiene). This table only rewrites
a phrase when the source line actually contains the English term, so it cannot
affect unrelated text.
"""

from __future__ import annotations

# term -> ((wrong translation fragment, preferred fragment), ...)
_ZH_TERMS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    ("health", (("卫生", "生命值"),)),
    ("mana", (("马纳", "法力值"), ("玛纳", "法力值"))),
    ("attack damage", (("攻击损害", "攻击力"), ("攻击伤害", "攻击力"))),
    ("quest", (("追寻", "任务"), ("探索任务", "任务"))),
    ("inventory", (("库存", "背包"),)),
    ("gold", (("库存黄金", "金币"), ("黄金", "金币"))),
    ("experience", (("经验值", "经验"),)),
    ("cooldown", (("冷却时间", "冷却"),)),
    ("armor", (("装甲", "护甲"), ("盔甲", "护甲"))),
    ("item", (("项目", "物品"),)),
    ("skill", (("技能", "技能"),)),
    ("level", (("水平", "等级"),)),
)


def apply_post_edits(text: str, source: str, target: str) -> str:
    if not text or target != "zh":
        return text
    lowered = source.lower()
    for term, pairs in _ZH_TERMS:
        if term not in lowered:
            continue
        for wrong, right in pairs:
            if wrong != right and wrong in text:
                text = text.replace(wrong, right)
    return text

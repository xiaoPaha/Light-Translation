"""Small, curated post-editing table for common game-UI mistranslations.

NLLB is trained on general text: short UI strings such as "Health 100" are often
translated with the literal meaning ("卫生" = hygiene). This table only rewrites
a phrase when the source line actually contains the English term, so it cannot
affect unrelated text.
"""

from __future__ import annotations

# term -> ((wrong translation fragment, preferred fragment), ...)
_ZH_TERMS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    # Stats / combat
    ("health", (("卫生", "生命值"), ("健康", "生命值"))),
    ("mana", (("马纳", "法力值"), ("玛纳", "法力值"))),
    ("attack damage", (("攻击损害", "攻击力"), ("攻击伤害", "攻击力"))),
    ("critical strike", (("关键打击", "暴击"), ("关键罢工", "暴击"), ("致命打击", "暴击"), ("批判性罢工", "暴击"))),
    ("critical", (("关键命中", "暴击命中"), ("批判", "暴击"))),
    ("magic resist", (("魔法抵抗", "魔法抗性"), ("魔术抵抗", "魔法抗性"), ("魔法阻力", "魔法抗性"))),
    ("life steal", (("生命窃取", "吸血"), ("生命偷取", "吸血"), ("生命被盗", "吸血"), ("生命盗窃", "吸血"))),
    ("damage", (("损害", "伤害"),)),
    ("armor", (("装甲", "护甲"), ("盔甲", "护甲"))),
    ("strength", (("强度", "力量"),)),
    ("level", (("水平", "等级"),)),
    # Inventory / progression
    ("inventory", (("库存", "背包"),)),
    ("gold", (("库存黄金", "金币"), ("黄金", "金币"))),
    ("experience", (("体验", "经验"), ("经验值", "经验"))),
    ("item", (("项目", "物品"),)),
    ("equipment", (("设备", "装备"),)),
    ("quest", (("追寻", "任务"),)),
    ("mission", (("使命", "任务"),)),
    ("objective", (("客观", "目标"),)),
    ("reward", (("奖赏", "奖励"),)),
    ("boss", (("老板", "首领"),)),
    ("dungeon", (("地牢", "地下城"),)),
    ("ranked", (("排名", "排位"),)),
    ("wave", (("波浪", "波次"),)),
    # Menus / controls
    ("shop", (("店铺", "商店"),)),
    ("card", (("卡片", "卡牌"),)),
    ("deck", (("甲板", "牌组"),)),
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

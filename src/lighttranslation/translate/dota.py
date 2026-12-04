"""DOTA2 chat / item / hero terminology profile.

This is a *specialised translation profile* on top of the local NLLB model, not a
separately trained neural network. It handles the things a general NMT model gets
wrong in a Dota 2 lobby:

* keep ``[All] Name:`` / ``Name:`` prefixes intact and translate only the body;
* understand 100+ in-game abbreviations (``gg``, ``b``, ``ss``, ``np``, ``tp`` …);
* replace hero and item abbreviations with the official Chinese names *before*
  NMT, which keeps names such as 敌法师 / 水晶室女 / 黑皇杖 exact;
* translate kill feeds and pause/disconnect messages as announcements;
* leave profanity as profanity instead of sanitising it;
* report ambiguous abbreviations (``np``, ``ss``) in a per-line note.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .glossary import apply_post_edits

PROFILE = {
    "id": "dota2",
    "name": "DOTA2 对局",
    "emoji": "⚔",
    "target_language": "简体中文",
    "tone": "像队友在耳机里说话：短、直接、口语化。骂人的话如实翻出对应的中文脏话，不要净化，也不要加码。",
    "context": (
        "这段文字来自 DOTA2 对局内的聊天框、计分板或英雄/物品说明。聊天经常是极短的"
        "英文、俄语、西班牙语、葡萄牙语混写，大量使用游戏内缩写（gg、b、sb、cm、tp、np），"
        "必须按 DOTA2 语境理解。保留说话人名字与频道前缀，逐条翻译。"
    ),
}


@dataclass(frozen=True)
class Term:
    zh: str
    en: str
    note: str = ""
    hero: bool = False


def _t(zh: str, en: str = "", note: str = "", hero: bool = False) -> Term:
    return Term(zh, en or zh, note, hero)


# fmt: off
TERMS: dict[str, Term] = {
    # --- chat / social -------------------------------------------------------
    "gg": _t("打得不错", "good game", "赛后客套，也可表示认输"),
    "ggwp": _t("打得不错，玩得好", "good game well played"),
    "glhf": _t("祝好运，玩得开心", "good luck have fun"),
    "hf": _t("玩得开心", "have fun"),
    "gl": _t("祝好运", "good luck"),
    "wp": _t("打得好", "well played"),
    "gj": _t("干得好", "good job"),
    "ez": _t("轻松拿下（嘲讽）", "easy"),
    "ty": _t("谢谢", "thank you"),
    "np": _t("没问题", "no problem", "选人/阵容语境下也可能是先知 Nature's Prophet"),
    "sry": _t("抱歉", "sorry"),
    "omg": _t("我的天", "oh my god"),
    "wtf": _t("什么鬼", "what the fuck"),
    "lol": _t("哈哈", "lol"),
    "jaja": _t("哈哈（西语）", "haha"),
    "xaxa": _t("哈哈（俄语）", "haha"),
    "xd": _t("哈哈", "lol"),
    "cyka": _t("婊子", "bitch", "俄语脏话"),
    "blyat": _t("操", "fuck", "俄语脏话"),
    "kys": _t("去死", "kill yourself", "极端辱骂"),
    "plz": _t("求你了", "please"),
    "pls": _t("求你了", "please"),
    "b": _t("撤", "back", "撤退/回城，不是 B 键"),
    "b now": _t("现在撤", "back now"),
    "go b": _t("撤", "go back"),
    "need b": _t("需要撤", "need to back"),
    "back": _t("撤", "back"),
    "brb": _t("马上回来", "be right back"),
    "afk": _t("挂机", "away from keyboard"),
    "dc": _t("掉线", "disconnect"),
    "lag": _t("卡顿", "lag"),
    "ping": _t("延迟", "ping", "动词指地图打信号"),
    "ss": _t("敌人不见了", "missing", "也可能是暗影萨满 / 风暴之灵，需看上下文"),
    "mia": _t("敌人不见了", "missing"),
    "miss": _t("敌人不见了", "missing"),
    "missing": _t("敌人不见了", "missing"),
    "mid or feed": _t("给我中单，不然我就送", "mid or feed"),
    "noob": _t("菜鸟", "noob"),
    "smurf": _t("小号", "smurf"),
    "boost": _t("代练", "boost"),
    "low prio": _t("小黑屋", "low priority"),
    "report": _t("举报", "report"),
    "commend": _t("点赞", "commend"),
    "mute": _t("屏蔽", "mute"),
    "pause": _t("暂停", "pause"),
    "unpause": _t("继续", "unpause"),
    "pos": _t("位置", "position"),
    # --- map / farming -------------------------------------------------------
    "mid": _t("中路", "mid"),
    "top": _t("上路", "top"),
    "bot": _t("下路", "bot"),
    "safelane": _t("优势路", "safe lane"),
    "offlane": _t("劣势路", "off lane"),
    "jungle": _t("野区", "jungle"),
    "gank": _t("抓人", "gank"),
    "roam": _t("游走", "roam"),
    "rosh": _t("肉山", "Roshan"),
    "aegis": _t("不朽盾", "Aegis"),
    "rax": _t("兵营", "barracks"),
    "ancient": _t("遗迹", "Ancient"),
    "t1": _t("一塔", "tier 1 tower"),
    "deny": _t("反补", "deny"),
    "last hit": _t("正补", "last hit"),
    "lh": _t("正补", "last hit"),
    "farm": _t("打钱", "farm"),
    "feed": _t("送", "feed"),
    "carry": _t("大哥", "carry"),
    "support": _t("辅助", "support"),
    "ult": _t("大招", "ultimate"),
    "cd": _t("冷却", "cooldown"),
    "mana": _t("蓝量", "mana"),
    "hp": _t("血量", "health"),
    "stun": _t("眩晕", "stun"),
    "silence": _t("沉默", "silence"),
    "dispel": _t("驱散", "dispel"),
    # --- items --------------------------------------------------------------
    "bkb": _t("黑皇杖", "Black King Bar"),
    "blink": _t("跳刀", "Blink Dagger"),
    "tp": _t("传送", "teleport"),
    "smoke": _t("开雾", "smoke"),
    "ward": _t("眼", "ward"),
    "sentry": _t("真眼", "sentry ward"),
    "observer": _t("假眼", "observer ward"),
    "dust": _t("粉", "dust"),
    "gem": _t("宝石", "gem"),
    "aghs": _t("神杖", "Aghanim's Scepter"),
    "shard": _t("魔晶", "Aghanim's Shard"),
    "cheese": _t("奶酪", "cheese"),
    "bounty": _t("赏金符", "bounty rune"),
    "rune": _t("符", "rune"),
    "tome": _t("经验书", "tome of knowledge"),
    "courier": _t("信使", "courier"),
    "manta": _t("分身斧", "Manta Style"),
    "diffusal": _t("散失", "Diffusal Blade"),
    "linkens": _t("林肯", "Linken's Sphere"),
    "satanic": _t("撒旦", "Satanic"),
    "shivas": _t("希瓦", "Shiva's Guard"),
    "butterfly": _t("蝴蝶", "Butterfly"),
    "daedalus": _t("代达罗斯", "Daedalus"),
    "mjollnir": _t("雷神之锤", "Mjollnir"),
    "skadi": _t("冰眼", "Eye of Skadi"),
    "radiance": _t("辉耀", "Radiance"),
    "heart": _t("龙心", "Heart of Tarrasque"),
    "abyssal": _t("深渊之刃", "Abyssal Blade"),
    "halberd": _t("天堂之戟", "Heaven's Halberd"),
    "euls": _t("吹风杖", "Eul's Scepter"),
    "lotus": _t("莲花", "Lotus Orb"),
    "glimmer": _t("微光", "Glimmer Cape"),
    "force": _t("推推棒", "Force Staff"),
    "orchid": _t("紫怨", "Orchid Malevolence"),
    "bloodthorn": _t("血棘", "Bloodthorn"),
    "sheep": _t("羊刀", "Scythe of Vyse"),
    "hex": _t("变羊", "hex"),
    "urn": _t("骨灰", "Urn of Shadows"),
    "vessel": _t("大骨灰", "Spirit Vessel"),
    "greaves": _t("卫戍之刃", "Guardian Greaves"),
    # --- heroes -------------------------------------------------------------
    "am": _t("敌法师", "Anti-Mage", hero=True),
    "cm": _t("水晶室女", "Crystal Maiden", "不是“厘米”", hero=True),
    "sf": _t("影魔", "Shadow Fiend", hero=True),
    "qop": _t("痛苦女王", "Queen of Pain", hero=True),
    "wk": _t("冥魂大帝", "Wraith King", hero=True),
    "pa": _t("幻影刺客", "Phantom Assassin", hero=True),
    "tb": _t("恐怖利刃", "Terrorblade", hero=True),
    "lc": _t("军团指挥官", "Legion Commander", hero=True),
    "sb": _t("裂魂人", "Spirit Breaker", "在这里是英雄，不是脏话", hero=True),
    "es": _t("撼地神牛", "Earthshaker", hero=True),
    "bh": _t("赏金猎人", "Bounty Hunter", hero=True),
    "od": _t("殁境神蚀者", "Outworld Destroyer", hero=True),
    "wd": _t("巫医", "Witch Doctor", hero=True),
    "dusa": _t("美杜莎", "Medusa", hero=True),
    "mk": _t("齐天大圣", "Monkey King", hero=True),
    "ck": _t("混沌骑士", "Chaos Knight", hero=True),
    "vs": _t("复仇之魂", "Vengeful Spirit", hero=True),
}
# fmt: on

_HERO_KEYS = {key for key, term in TERMS.items() if term.hero}
_AMBIGUOUS = {"np", "ss"}
_UI_LABELS = {
    "quest",
    "objective",
    "tip",
    "note",
    "item",
    "ability",
    "level",
    "gold",
    "health",
    "mana",
    "status",
    "reward",
}
_HERO_CONTEXT = re.compile(
    r"\b(pick|picked|ban|banned|carry|mid|offlane|safelane|support|pos|hero|team|enemy|ally|player|draft|counter|using|play)\b",
    re.IGNORECASE,
)
_CHANNEL_RE = re.compile(r"^(\[(?:所有人|队伍|全部|All|Team|Radiant|Dire)\]\s*)", re.IGNORECASE)
_SPEAKER_RE = re.compile(r"^([A-Za-z0-9_\-\[\]\.\u4e00-\u9fff]{1,24})[:：]\s*(.+)$")
_KILL_RE = re.compile(r"^(.{1,48}?)\s+killed\s+(.{1,48})$", re.IGNORECASE)
_KILLED_BY_RE = re.compile(r"^(.{1,48}?)\s+was killed by\s+(.{1,48})$", re.IGNORECASE)
_ABANDON_RE = re.compile(r"^(.{1,48}?)\s+(?:has )?abandoned(?: the game)?\.?$", re.IGNORECASE)
_DISCONNECT_RE = re.compile(r"^(.{1,48}?)\s+(?:has )?disconnected\.?$", re.IGNORECASE)
_LATIN_RE = re.compile(r"[A-Za-z]")
_CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
_SPANISH_RE = re.compile(
    r"\b(que|por|para|pero|como|jaja|jajaja|gracias|noob|mierda|puta|el|la|los|las|es|eres|vamos)\b",
    re.IGNORECASE,
)
_PORTUGUESE_RE = re.compile(
    r"\b(voc[eê]|n[aã]o|obrigad[oa]|jogo|time|merda|porra|caralho|n[ií]vel|vamos)\b",
    re.IGNORECASE,
)


@dataclass
class _Prepared:
    prefix: str = ""
    body: str = ""
    direct: str | None = None
    expanded: str = ""
    note: str = ""
    needs_nmt: bool = False
    nmt_source: str = "en"


@dataclass
class DotaTranslation:
    translations: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _compile_terms() -> tuple[re.Pattern, dict[str, Term]]:
    ordered = sorted(TERMS.items(), key=lambda item: len(item[0]), reverse=True)
    pattern = re.compile(
        r"(?<![A-Za-z0-9_])(" + "|".join(re.escape(key) for key, _ in ordered) + r")(?![A-Za-z0-9_])",
        re.IGNORECASE,
    )
    lookup = {key.lower(): term for key, term in ordered}
    return pattern, lookup


_TERM_RE, _TERM_LOOKUP = _compile_terms()


def _split_prefix(text: str) -> tuple[str, str]:
    channel = ""
    match = _CHANNEL_RE.match(text)
    if match:
        channel = match.group(1)
        text = text[match.end() :]
    speaker = _SPEAKER_RE.match(text)
    if speaker and speaker.group(1).strip().lower() not in _UI_LABELS:
        return channel + speaker.group(1).strip() + ": ", speaker.group(2).strip()
    return channel, text.strip()


def _replace_terms(body: str, source: str) -> tuple[str, list[str]]:
    notes: list[str] = []
    hero_context = bool(_HERO_CONTEXT.search(body))

    def repl(match: re.Match) -> str:
        raw = match.group(1)
        key = raw.lower()
        term = _TERM_LOOKUP.get(key)
        if term is None:
            return raw
        if key == "am" and re.search(r"\b(i am|am i)\b", body, re.IGNORECASE):
            return raw
        if key == "np":
            if hero_context:
                notes.append("np 按“先知”理解；也可能是 no problem")
                return "先知"
            notes.append("np 按“没问题”理解；也可能是先知")
            return "没问题"
        if key == "ss":
            if hero_context:
                notes.append("ss 按“暗影萨满”理解；也可能是 missing / 风暴之灵")
                return "暗影萨满"
            notes.append("ss 按“敌人不见了”理解；也可能是暗影萨满 / 风暴之灵")
            return "敌人不见了"
        if key == "sb":
            notes.append("sb 按英雄“裂魂人”理解；也可能是中文脏话缩写")
        return term.zh

    expanded = _TERM_RE.sub(repl, body)
    return expanded, notes


def _detect_source(body: str, configured: str) -> str:
    # Cyrillic is unambiguous and common in mixed Dota lobbies.
    if _CYRILLIC_RE.search(body):
        return "ru"
    if _PORTUGUESE_RE.search(body):
        return "pt"
    if _SPANISH_RE.search(body):
        return "es"
    if configured not in ("auto", ""):
        return configured
    return "en"


def _announcement(text: str) -> str | None:
    stripped = text.strip()
    lower = stripped.lower()
    if lower in ("game is paused", "game paused"):
        return "游戏已暂停"
    if lower in ("game is resumed", "game resumed", "game is unpaused"):
        return "游戏已继续"
    if lower in ("waiting for players",):
        return "等待玩家"
    match = _KILLED_BY_RE.match(stripped)
    if match:
        return f"{match.group(1).strip()} 被 {match.group(2).strip()} 击杀"
    match = _KILL_RE.match(stripped)
    if match:
        return f"{match.group(1).strip()} 击杀了 {match.group(2).strip()}"
    match = _ABANDON_RE.match(stripped)
    if match:
        return f"{match.group(1).strip()} 已放弃比赛"
    match = _DISCONNECT_RE.match(stripped)
    if match:
        return f"{match.group(1).strip()} 掉线了"
    return None


def prepare(text: str, source: str = "auto") -> _Prepared:
    prepared = _Prepared()
    prefix, body = _split_prefix(text)
    prepared.prefix = prefix
    prepared.body = body
    prepared.nmt_source = _detect_source(body, source)
    if not body:
        prepared.direct = prefix.rstrip()
        return prepared

    announcement = _announcement(body)
    if announcement is not None:
        prepared.direct = prefix + announcement
        return prepared

    expanded, notes = _replace_terms(body, source)
    prepared.expanded = expanded
    prepared.note = "；".join(dict.fromkeys(notes))

    # A pure term / term-soup line needs no NMT at all.
    if expanded.strip() and not _LATIN_RE.search(expanded):
        prepared.direct = prefix + expanded
        return prepared

    prepared.needs_nmt = True
    return prepared


def translate_lines(
    texts: list[str],
    source: str,
    target: str,
    engine,
) -> DotaTranslation:
    """Translate Dota 2 chat with the terminology profile.

    ``engine`` must expose ``translate_mixed(texts, sources, target)``.
    """
    if target != "zh":
        return DotaTranslation(list(engine.translate(texts, source, target)), [""] * len(texts))

    prepared = [prepare(text, source) for text in texts]
    pending = [(index, item) for index, item in enumerate(prepared) if item.needs_nmt]
    nmt_results: dict[int, str] = {}
    if pending:
        results = engine.translate_mixed(
            [item.expanded for _index, item in pending],
            [item.nmt_source for _index, item in pending],
            target,
        )
        for (index, _item), result in zip(pending, results):
            nmt_results[index] = result

    translations: list[str] = []
    notes: list[str] = []
    for index, item in enumerate(prepared):
        if item.direct is not None:
            text = item.direct
        elif item.needs_nmt:
            text = nmt_results.get(index, "")
            if item.body:
                text = apply_post_edits(text, item.body, target)
        else:
            text = item.prefix + item.expanded
        if item.prefix and text and not text.startswith(item.prefix):
            text = item.prefix + text
        translations.append(text.strip())
        notes.append(item.note)
    return DotaTranslation(translations, notes)

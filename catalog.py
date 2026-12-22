import json
import re
from pathlib import Path


RECIPE_CATALOG_PATH = Path(__file__).resolve().parent / "data" / "recipes.json"
TRACKED_RECIPE_OUTPUTS = re.compile(r"\b(?:bar|essence|acid|dye)\b|\bfire oil\b", re.IGNORECASE)

# Market and recipe item names checked against Wowhead's Forever Traditional Chinese tooltips on 2026-12-18.
TRANSLATIONS = {
    118: "初級治療藥水",
    730: "魚人的眼球",
    765: "銀葉草",
    785: "魔皇草",
    858: "次級治療藥水",
    929: "治療藥水",
    1288: "大毒囊",
    1710: "強效治療藥水",
    2447: "寧神花",
    2449: "地根草",
    2450: "石南草",
    2452: "雨燕草",
    2453: "跌打草",
    2454: "初級力量藥劑",
    2455: "初級法力藥水",
    2456: "初級活力藥水",
    2457: "初級敏捷藥劑",
    2458: "初級堅韌藥劑",
    2459: "迅捷藥水",
    2593: "一瓶暴風城黃酒",
    2633: "密林藥劑",
    3087: "一杯微光酒",
    3355: "野鋼花",
    3356: "皇血草",
    3357: "活根草",
    3358: "卡德加的鬍鬚",
    3369: "墓地苔",
    3371: "空瓶",
    3372: "鉛瓶",
    3382: "初級食人妖之血藥劑",
    3383: "智慧藥劑",
    3384: "初級抗魔藥水",
    3385: "次級法力藥水",
    3386: "清毒藥水",
    3387: "有限無敵藥水",
    3388: "次級食人妖之血藥劑",
    3389: "次級防禦藥劑",
    3390: "次級敏捷藥劑",
    3391: "巨魔之力藥劑",
    3575: "鐵錠",
    3577: "金錠",
    3818: "枯葉草",
    3819: "冬刺草",
    3820: "荊棘藻",
    3821: "金棘草",
    3823: "次級隱形藥水",
    3824: "暗影之油",
    3825: "次級堅韌藥劑",
    3826: "食人妖之血藥劑",
    3827: "法力藥水",
    3828: "偵測次級隱形藥水",
    3829: "冰霜之油",
    3858: "秘銀礦石",
    3860: "秘銀錠",
    3928: "超強治療藥水",
    4342: "紫色染料",
    4402: "火囊",
    4596: "初級透明治療藥水",
    4623: "次級石盾藥水",
    4625: "火焰花",
    5631: "怒氣藥水",
    5633: "暴怒藥水",
    5634: "自由行動藥劑",
    5635: "鋒利的爪子",
    5637: "大牙齒",
    5996: "水下呼吸藥水",
    5997: "初級防禦藥劑",
    6037: "真銀錠",
    6048: "暗影防護藥水",
    6049: "火焰防護藥水",
    6050: "冰霜防護藥水",
    6051: "神聖防護藥水",
    6052: "自然防護藥水",
    6149: "強效法力藥水",
    6358: "黑口魚",
    6359: "火鰭鯛",
    6370: "黑口魚油",
    6371: "火焰之油",
    6372: "速遊藥水",
    6373: "火焰之力藥劑",
    6522: "變異魚",
    6662: "增長藥劑",
    7067: "元素之土",
    7068: "元素火焰",
    7069: "元素空氣",
    7070: "元素之水",
    7076: "大地精華",
    7077: "火焰之心",
    7078: "火焰精華",
    7080: "水之精華",
    7082: "空氣精華",
    7972: "亡靈腐液",
    8153: "野葡萄藤",
    8827: "水上行走藥水",
    8831: "紫蓮花",
    8836: "阿薩斯之淚",
    8838: "太陽草",
    8839: "盲目草",
    8845: "幽靈菇",
    8846: "格羅姆之血",
    8925: "水晶瓶",
    8949: "敏捷藥劑",
    8951: "防禦藥劑",
    8956: "獻祭之油",
    9030: "滋補藥水",
    9036: "抗魔藥水",
    9061: "哥布林火箭燃油",
    9088: "阿薩斯的禮物",
    9144: "野葡萄藥水",
    9149: "點金石",
    9154: "偵測不死生物藥水",
    9155: "秘法藥劑",
    9172: "隱形藥水",
    9179: "強效聰穎藥劑",
    9187: "強效敏捷藥劑",
    9197: "夢境幻象藥水",
    9206: "強效力量藥劑",
    9210: "幻象染料",
    9224: "屠魔藥水",
    9233: "偵測惡魔藥水",
    9260: "烈性朗姆酒",
    9262: "黑色硫酸鹽",
    9264: "暗影之力藥劑",
    10286: "野性之心",
    10592: "貓眼藥水",
    10620: "瑟銀礦石",
    11176: "夢境之塵",
    12190: "昏睡藥水",
    12359: "瑟銀錠",
    12360: "奧金錠",
    12363: "秘法水晶",
    12803: "生命精華",
    12804: "強力魔精油",
    12808: "死靈精華",
    12820: "冬泉火水",
    12938: "英雄之血",
    13422: "石鱗鰻",
    13423: "石鱗魚油",
    13442: "強效怒氣藥水",
    13443: "超強法力藥水",
    13444: "極效法力藥水",
    13445: "強效防禦藥劑",
    13446: "極效治療藥水",
    13447: "先知藥劑",
    13452: "貓鼬藥劑",
    13453: "蠻力藥劑",
    13454: "強效秘法藥劑",
    13455: "強效石盾藥水",
    13456: "強效冰霜防護藥水",
    13457: "強效火焰防護藥水",
    13458: "強效自然防護藥水",
    13459: "強效暗影防護藥水",
    13460: "強效神聖防護藥水",
    13461: "強效秘法防護藥水",
    13462: "淨化藥水",
    13463: "夢葉草",
    13464: "黃金蔘",
    13465: "山鼠草",
    13466: "瘟疫花",
    13467: "冰蓋草",
    13468: "黑蓮花",
    13503: "煉金石",
    13506: "石化精煉藥水",
    13510: "泰坦精煉藥水",
    13511: "智慧精煉藥水",
    13512: "超級能量精煉藥水",
    13513: "多重抗性精煉藥劑",
    17708: "冰霜之力藥劑",
    18253: "極效活力藥水",
    18256: "灌魔之瓶",
    18294: "強效水下呼吸藥水",
    19931: "古拉巴什瘋狂魔精",
    19943: "極效魔精",
    20002: "強效昏睡藥水",
    20004: "極效食人妖之血藥劑",
    20007: "法師之血藥劑",
    20008: "活力行動藥水",
    21546: "神聖之力藥劑",
    241650: "極效透明治療藥水",
    246948: "蒸餾火水",
    247239: "次級透明治療藥水",
    247240: "透明治療藥水",
    247241: "強效透明治療藥水",
    247242: "超強透明治療藥水",
    247754: "初級秘法藥劑",
    247755: "初級原力藥劑",
    248819: "惡魔水晶",
    248821: "魔鼠草",
    248822: "死亡蓮花",
    248823: "惡夢葉草",
    249274: "窒息藤蔓",
    249399: "褶邊地衣",
    249391: "黃鐵",
    249409: "天藍染料",
    249410: "硫酸",
    249424: "玫瑰冠草",
    249430: "洋紅染料",
    249431: "翠綠染料",
    250327: "掠食感官藥水",
    250328: "靈巧藥劑",
    250329: "方陣藥劑",
    250330: "初級教士藥劑",
    250331: "次級教士藥劑",
    250332: "教士藥劑",
    250333: "強效教士藥劑",
    250334: "堅韌藥劑",
    250335: "強效堅韌藥劑",
    250336: "邪惡再生藥劑",
    250337: "貓頭鷹藥劑",
    250338: "賢者藥劑",
    250339: "初級法師之血藥劑",
    250340: "次級法師之血藥劑",
    250341: "強效法師之血藥劑",
    250342: "次級秘法藥劑",
    250343: "自然之力藥劑",
    250344: "初級精神藥劑",
    250345: "次級精神藥劑",
    250346: "精神藥劑",
    250347: "強效精神藥劑",
    250348: "鯨魚藥劑",
    250349: "力量藥劑",
    250350: "凶暴藥劑",
    250351: "灰熊藥劑",
    250353: "次級智力藥劑",
    250354: "智力藥劑",
    250932: "初級法爆藥水",
    250933: "次級法爆藥水",
    250934: "法爆藥水",
    250935: "強效法爆藥水",
    250936: "超強法爆藥水",
    250937: "極效法爆藥水",
    250938: "初級狂亂藥水",
    250939: "次級狂亂藥水",
    250940: "狂亂藥水",
    250941: "強效狂亂藥水",
    250942: "超強狂亂藥水",
    250943: "極效狂亂藥水",
    250944: "初級治癒者藥水",
    250945: "次級治癒者藥水",
    250946: "治癒者藥水",
    250947: "強效治癒者藥水",
    250948: "超強治癒者藥水",
    250949: "極效治癒者藥水",
    250950: "毒血藥水",
    250951: "腐蝕煙霧藥水",
    250953: "龍火藥水",
    250954: "元素淨化藥水",
    250955: "野獸殺手藥水",
    251290: "軍團鋼錠",
    251291: "沉重瑟銀錠",
    264121: "工匠令狀：多重抗性精煉藥劑",
    268415: "普通草藥種子",
    268416: "優秀草藥種子",
    268417: "奇特草藥種子",
    268418: "稀少草藥種子",
    273125: "巫妖的食指",
    274273: "自然精度精煉藥劑",
    274274: "自然侵略精煉藥劑",
    274275: "自然精準精煉藥劑",
    274276: "自然迅捷精煉藥劑",
    279956: "法力井",
    279970: "發酵罐",
    279990: "鍊金實驗室",
}

HOUSE_NAMES = {
    110: ("PvP", "Alliance"), 113: ("PvP", "Horde"), 116: ("PvP", "Blackwater"),
    111: ("Normal", "Alliance"), 114: ("Normal", "Horde"), 117: ("Normal", "Blackwater"),
    112: ("Hardcore (unconfirmed)", "Alliance"), 115: ("Hardcore (unconfirmed)", "Horde"),
    118: ("Hardcore (unconfirmed)", "Blackwater"),
    119: ("RP", "Alliance"), 120: ("RP", "Horde"), 121: ("RP", "Blackwater"),
    123: ("RP-PvP", "Alliance"), 124: ("RP-PvP", "Horde"), 125: ("RP-PvP", "Blackwater"),
}


def recipe_rows() -> list[dict]:
    catalog = json.loads(RECIPE_CATALOG_PATH.read_text(encoding="utf-8"))
    if not isinstance(catalog, dict) or not isinstance(catalog.get("rows"), list):
        raise ValueError("Invalid recipe catalog")
    return catalog["rows"]


def recipe_ingredients() -> dict[int, dict]:
    ingredients = {}
    for row in recipe_rows():
        if not isinstance(row, dict) or not isinstance(row.get("reagents"), list):
            raise ValueError("Invalid recipe reagents")
        for reagent in row["reagents"]:
            if (not isinstance(reagent, dict) or not isinstance(reagent.get("item_id"), int) or
                    isinstance(reagent["item_id"], bool) or reagent["item_id"] <= 0 or
                    not isinstance(reagent.get("name"), str) or not reagent["name"].strip()):
                raise ValueError("Invalid recipe ingredient")
            item_id = reagent["item_id"]
            ingredients[item_id] = {"id": item_id, "name": reagent["name"],
                                    "name_zh": TRANSLATIONS.get(item_id) or reagent.get("name_zh")}
    return ingredients


def recipe_outputs() -> dict[int, dict]:
    outputs = {}
    for row in recipe_rows():
        item = row["item"]
        if (not isinstance(item, dict) or not isinstance(item.get("item_id"), int) or
                isinstance(item["item_id"], bool) or item["item_id"] <= 0 or
                not isinstance(item.get("name"), str) or not item["name"].strip()):
            raise ValueError("Invalid recipe output")
        if item.get("auctionable") is False:
            continue
        item_id = item["item_id"]
        outputs[item_id] = {"id": item_id, "name": item["name"],
                            "name_zh": TRANSLATIONS.get(item_id) or item.get("name_zh")}
    return outputs


def tracked_recipe_outputs() -> dict[int, dict]:
    return {item_id: item for item_id, item in recipe_outputs().items()
            if TRACKED_RECIPE_OUTPUTS.search(item["name"])}


def category(item: dict) -> str | None:
    name = item["name"].lower()
    subclass = item.get("item_subclass", "").lower()
    if "vial" in name:
        return "vial"
    if subclass == "herb":
        return "herb"
    if "flask" in name and item.get("item_class") == "Consumable":
        return "flask"
    if subclass == "potions":
        return "potion"
    if subclass == "elixirs":
        return "elixir"
    return None

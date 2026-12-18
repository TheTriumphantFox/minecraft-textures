"""
gen_words.py -- the pack's words: lang names for what is redrawn as One Piece, and the title screen's splashes.

Rule: a name changes only where its picture did (paintings, the eight Jolly Roger banner patterns, the mobs
gen_monsters.py recasts, and their spawn eggs, gen_treasure.py's items and sherds, gen_story.py's ships, Kaido and Laboon).
A pack's en_us.json is merged key by key over the game's, so it holds only the keys it changes, and
only keys that game version has. splashes.txt is replaced whole, so it is vanilla's list with ours
added after it (hm's pick: mix them). Lines are about the One Piece world only.

  python3 gen_words.py      # hand_text/<version>/{lang/en_us.json, texts/splashes.txt}

gen_op.py and gen_op_1211.py copy hand_text/<version>/ into the pack's assets/minecraft/.
"""
import json
import zipfile
from pathlib import Path

import gen_flags
import gen_monsters
import gen_paintings
import gen_story
import gen_treasure

HERE = Path(__file__).resolve().parent
REF = Path.home() / "Projects/minecraft-reference"
VERSIONS = {"26.4": REF / "26.4/client.jar", "1.21.1": REF / "1.21.1/client.jar"}
OUT = HERE / "hand_text"

COLOURS = {"white": "White", "orange": "Orange", "magenta": "Magenta", "light_blue": "Light Blue", "yellow": "Yellow", "lime": "Lime",
           "pink": "Pink", "gray": "Gray", "light_gray": "Light Gray", "cyan": "Cyan", "purple": "Purple", "blue": "Blue",
           "brown": "Brown", "green": "Green", "red": "Red", "black": "Black"}

SPLASHES = """Set sail!
The One Piece is real!
King of the Pirates!
Meat!
Grand Line ahead!
Mind the Sea Kings!
Log Pose set!
Wanted: dead or alive!
Beri accepted here!
Gum-Gum!
Don't eat the swirly fruit... unless?
Now with Den Den Mushi!
Sanji is cooking!
Zoro got lost again!
Nami wants her Beri!
Usopp has 8,000 followers!
SUPER!
Yohohoho!
Shishishi!
Calm Belt: no wind, many Sea Kings!
Red Line ahead!
Reverse Mountain: sail uphill!
Laugh Tale awaits!
Nothing happened.
Join my crew!
Inherited will!
Thousand Sunny, full speed!
Going Merry forever!
Drink Bink's Sake!
Bounty rising!
Hoist the Jolly Roger!
Nakama!
Devil Fruit users can't swim!
Haki not included!
Cola-powered!
Mikan season!
Poneglyph found!
Every villager has a dream!
Chopper is not a raccoon dog!
The New World!
Vivre card attached!
Fish-Man Island is 10,000 m down!
Skypiea is up there somewhere!
Mind the Marines!
Watch out for Admirals!
Oro Jackson!
Gear Second!
Gomu Gomu no Pistol!
Three-sword style!
Sky walk!
Coup de Burst!
Dreams never end!
To the end of the Grand Line!
X marks the spot!
Cherry blossoms in the snow!
Paddle steamer at sea!
Buggy says hi!
The Baratie is open!
News Coo delivery!
"""


def vanilla_lang(jar):
    with zipfile.ZipFile(jar) as z:
        return json.loads(z.read("assets/minecraft/lang/en_us.json")), z.read("assets/minecraft/texts/splashes.txt").decode("utf-8")


def lang_for(vanilla, version):
    out = {}
    for name, (title, author, _) in gen_paintings.PAINTINGS.items():
        out[f"painting.minecraft.{name}.title"] = title
        out[f"painting.minecraft.{name}.author"] = author
    for pat, label in gen_flags.NAMES.items():
        out[f"item.minecraft.{pat}_banner_pattern.desc"] = label
        out[f"item.minecraft.{pat}_banner_pattern.new"] = f"{label} Banner Pattern"
        for key, colour in COLOURS.items():
            out[f"block.minecraft.banner.{pat}.{key}"] = f"{colour} {label}"
    for mob, (label, only) in gen_monsters.NAMES.items():
        if only in (None, version):
            out[f"entity.minecraft.{mob}"] = label
            out[f"item.minecraft.{mob}_spawn_egg"] = f"{label} Spawn Egg"
    for item, label in gen_treasure.NAMES.items():
        out[f"item.minecraft.{item}"] = label
    out.update(gen_story.NAMES)
    return {k: v for k, v in sorted(out.items()) if k in vanilla}


def main():
    ours = [l for l in SPLASHES.splitlines() if l.strip()]
    assert len(ours) == len(set(ours)), "a splash line is repeated"
    for version, jar in VERSIONS.items():
        vanilla, splashes = vanilla_lang(jar)
        lang = lang_for(vanilla, version)
        d = OUT / version
        (d / "lang").mkdir(parents=True, exist_ok=True)
        (d / "texts").mkdir(parents=True, exist_ok=True)
        (d / "lang/en_us.json").write_text(json.dumps(lang, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        old = [l for l in splashes.splitlines() if l.strip()]
        (d / "texts/splashes.txt").write_text("\n".join(old + [l for l in ours if l not in old]) + "\n", encoding="utf-8")
        print(f"{version}: {len(lang)} lang keys, {len(old)} vanilla + {len(ours)} new splashes -> {d}")


if __name__ == "__main__":
    main()

"""Source sampling for the next Chinese pilot; old source exports stay archival.

Social names use chinayin/random-nickname (Apache-2.0), pinned below.
The PHP word lists are read from the existing source snapshot. Python implements
the four templates; its random stream is not claimed to match PHP's stream.
"""
import hashlib
import json
import random
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE / "name_generation/work_records/2026-11-01-nickname-generators"
NICKNAME_SOURCE = SNAPSHOT / "chinayin-RandomNickname.php"
NICKNAME_COMMIT = "26f0b9cbef4321ddb4973f8a6b3e958428e79574"
SUFFIX_FILE = HERE / "name_generation/newspaper/reports/suffix_counts.json"
SUFFIXES = ("日报", "晚报", "时报", "晨报", "都市报", "商报")
AGENCIES = {"person": "公安局", "organization": "市场监督管理局",
            "location": "统计局", "building": "住房和城乡建设局",
            "event": "文化和旅游局", "event_sports": "体育局",
            "product": "市场监督管理局", "art": "文化和旅游局"}
SPORTS_WORDS = ("马拉松", "运动会", "体育", "联赛", "锦标赛")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_words(text, variable):
    match = re.search(r"\$" + variable + r"\s*=\s*\[(.*?)\];", text, re.S)
    if match is None:
        raise ValueError(f"Missing PHP word list: {variable}")
    return list(dict.fromkeys(re.findall(r"'([^']+)'", match[1])))


class SourceSampler:
    """A batch-local RNG and uniqueness set; call once before reversing tables."""

    def __init__(self, seed=20261104, source_path=None):
        from places_zh import SOURCE_PLACES_GOV, SOURCE_PLACES_NEWS, ENTITY_PLACES
        self.seed = seed
        self.rng = random.Random(seed)
        self.gov_places = list(SOURCE_PLACES_GOV)
        self.news_places = list(SOURCE_PLACES_NEWS)
        if set(self.gov_places + self.news_places) & set(ENTITY_PLACES):
            raise ValueError("Source and entity place names overlap")
        self.source_path = Path(source_path or HERE / "data/sources_zh.json")
        self.old_sources = json.loads(self.source_path.read_text())
        self.people = self.old_sources["person"]
        text = NICKNAME_SOURCE.read_text()
        self.adjectives = read_words(text, "adjective")
        self.nouns = read_words(text, "noun")
        if (len(self.adjectives), len(self.nouns)) != (247, 231):
            raise ValueError("Pinned nickname word lists do not match expected counts")
        counts = json.loads(SUFFIX_FILE.read_text())["selected_meaningful_endings"]
        counts = {x["ending"]: x["count"] for x in counts}
        self.weights = [counts[x] for x in SUFFIXES]
        self.seen = set()
        self.social_log = []

    def social(self, pair_key=None):
        for _ in range(100000):
            template = self.rng.randrange(4)
            if template == 0:
                words = [self.rng.choice(self.adjectives), self.rng.choice(self.nouns)]
                username = f"{words[0]}的{words[1]}"
                label = "形容词的名词"
            else:
                words = [self.rng.choice(self.nouns), self.rng.choice(self.nouns)]
                joiner = ("爱", "和", "与")[template - 1]
                username = f"{words[0]}{joiner}{words[1]}"
                label = f"名词{joiner}名词2"
            if username in self.seen:
                continue
            self.seen.add(username)
            item = {"name": f"用户 @{username}", "username": username,
                    "platform": None, "category": "social_media",
                    "template": label, "words": words, "pair_key": pair_key}
            self.social_log.append(item)
            return dict(item)
        raise RuntimeError("Unable to find another unique nickname")

    def draw(self, category, entity, pair_key=None):
        if category is None:
            return None
        if category == "no_source":
            return {"name": "无可用信源", "category": category}
        if category == "social_media":
            return self.social(pair_key)
        if category == "person":
            return {**self.rng.choice(self.people), "category": category}
        if category == "newspaper":
            place = self.rng.choice(self.news_places)
            suffix = self.rng.choices(SUFFIXES, weights=self.weights, k=1)[0]
            return {"name": place + suffix, "location": place,
                    "suffix": suffix, "category": category}
        if category == "government":
            key = entity["entity_class"]
            if key == "event" and any(w in entity["name"] for w in SPORTS_WORDS):
                key = "event_sports"
            agency, place = AGENCIES[key], self.rng.choice(self.gov_places)
            return {"name": f"{place}市{agency}", "location": place,
                    "agency": agency, "entity_class": key, "category": category}
        raise ValueError(f"Unknown source category: {category}")

    def provenance(self):
        return {"seed": self.seed, "generator": "chinayin/random-nickname",
                "commit": NICKNAME_COMMIT, "license": "Apache-2.0",
                "source_sha256": sha(NICKNAME_SOURCE),
                "license_sha256": sha(SNAPSHOT / "chinayin-LICENSE"),
                "script_sha256": sha(__file__),
                "social_label_format": "用户 @{username}; no platform name",
                "word_counts": {"adjectives": 247, "nouns": 231},
                "nickname_rules": "Four equiprobable templates; no appended digits; no semantic filtering; batch deduplication.",
                "source_export_sha256": sha(self.source_path),
                "suffix_counts_sha256": sha(SUFFIX_FILE),
                "suffix_weights": dict(zip(SUFFIXES, self.weights)),
                "agency_by_entity_class": AGENCIES,
                "source_places": {"government": self.gov_places, "newspaper": self.news_places},
                "social_names": self.social_log}

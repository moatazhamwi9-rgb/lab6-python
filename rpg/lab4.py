"""Lab 4: structural and behavioral design patterns for the RPG."""
from __future__ import annotations

import json
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Callable

from . import items
from .camp import Merchant
from .combat import Battle, BattleReport, Combatant, Hit, Outcome
from .core import Dice, UnknownCodeError
from .enemies import AbstractEnemy, Dragon, Enemy, Goblin, Skeleton
from .hero import Hero, HeroClass
from .items import Armor, Item, ItemCatalog, Weapon
from .world import (
    Crypt, DragonLair, ExpeditionReport, Forest, Location, LocationRegistry, Rewards
)


# -------------------- Strategy --------------------
class Action:
    ATTACK = "attack"
    POWER = "power"
    DEFEND = "defend"


class Tactic(ABC):
    code = "balanced"
    display_name = "متوازنة"

    @abstractmethod
    def choose_action(self, round_number: int, hero: Combatant, enemy: Combatant) -> str:
        raise NotImplementedError


class BalancedTactic(Tactic):
    def choose_action(self, round_number, hero, enemy):
        return Action.ATTACK


class AggressiveTactic(Tactic):
    code = "aggressive"
    display_name = "هجومية"

    def choose_action(self, round_number, hero, enemy):
        return Action.POWER if round_number % 2 == 0 else Action.ATTACK


class CautiousTactic(Tactic):
    code = "cautious"
    display_name = "حذرة"

    def choose_action(self, round_number, hero, enemy):
        if hero.health < hero.max_health * 0.4:
            return Action.DEFEND
        return Action.ATTACK


# -------------------- Chain of Responsibility --------------------
@dataclass
class Damage:
    amount: int
    evaded: bool = False
    absorbed: int = 0


class DamageHandler:
    def __init__(self):
        self._next = None

    def set_next(self, handler: "DamageHandler"):
        self._next = handler
        return handler

    def handle(self, damage: Damage, rng: random.Random):
        self.apply(damage, rng)
        if self._next and damage.amount > 0 and not damage.evaded:
            self._next.handle(damage, rng)
        return damage

    def apply(self, damage: Damage, rng: random.Random):
        pass


class EvasionHandler(DamageHandler):
    def __init__(self, chance=0.15):
        super().__init__()
        self.chance = chance

    def apply(self, damage, rng):
        if rng.random() < self.chance:
            damage.evaded = True
            damage.amount = 0


class ArmorHandler(DamageHandler):
    def __init__(self, reduction=0.2):
        super().__init__()
        self.reduction = reduction

    def apply(self, damage, rng):
        before = damage.amount
        damage.amount = max(0, round(before * (1 - self.reduction)))
        damage.absorbed += before - damage.amount


class BarrierHandler(DamageHandler):
    def __init__(self, capacity=8):
        super().__init__()
        self.capacity = capacity

    def apply(self, damage, rng):
        absorbed = min(self.capacity, damage.amount)
        damage.amount -= absorbed
        damage.absorbed += absorbed


def default_defense_chain():
    evade = EvasionHandler(0.10)
    armor = ArmorHandler(0.20)
    barrier = BarrierHandler(5)
    evade.set_next(armor).set_next(barrier)
    return evade


# -------------------- Decorator --------------------
class EnemyDecorator(Enemy):
    """Wraps an enemy and adds a composable combat modifier."""
    def __init__(self, enemy: Enemy):
        self.enemy = enemy

    @property
    def code(self): return self.enemy.code

    @property
    def name(self): return self.enemy.name

    @property
    def health(self): return self.enemy.health

    @property
    def max_health(self): return self.enemy.max_health

    @property
    def experience_reward(self): return self.enemy.experience_reward

    def is_alive(self): return self.enemy.is_alive()

    def receive_hit(self, damage): return self.enemy.receive_hit(damage)

    def roll_gold_reward(self): return self.enemy.roll_gold_reward()


class PowerfulEnemy(EnemyDecorator):
    @property
    def name(self): return "قوي " + self.enemy.name

    def roll_damage(self):
        hit = self.enemy.roll_damage()
        return Hit(round(hit.damage * 1.5), hit.critical)


class ArmoredEnemy(EnemyDecorator):
    @property
    def name(self): return "مدرع " + self.enemy.name

    def roll_damage(self): return self.enemy.roll_damage()

    def receive_hit(self, damage):
        return self.enemy.receive_hit(max(1, round(damage * 0.7)))


class DoubleStrikeEnemy(EnemyDecorator):
    @property
    def name(self): return "مزدوج الهجوم " + self.enemy.name

    @property
    def attacks_per_turn(self): return 2

    def roll_damage(self): return self.enemy.roll_damage()


# -------------------- Adapter --------------------
class HauntedWeaponEnemy(Enemy):
    """Adapts an Item/Weapon to the Enemy interface."""
    def __init__(self, weapon: Weapon):
        self.weapon = weapon
        self._health = max(45, weapon.damage * 5)

    @property
    def code(self): return "haunted-" + self.weapon.code

    @property
    def name(self): return "سلاح مسكون: " + self.weapon.name

    @property
    def health(self): return self._health

    @property
    def max_health(self): return max(45, self.weapon.damage * 5)

    @property
    def experience_reward(self): return self.weapon.price // 2

    def roll_gold_reward(self): return Dice().roll(10, max(10, self.weapon.price // 3))

    def is_alive(self): return self._health > 0

    def roll_damage(self): return self.weapon.roll_damage()

    def receive_hit(self, damage):
        dealt = max(1, damage)
        self._health = max(0, self._health - dealt)
        return dealt


class HauntedManor(Location):
    CODE = "haunted-manor"

    def __init__(self, catalog: ItemCatalog):
        super().__init__(self.CODE, "القصر المسكون", 2, catalog)

    def create_enemy(self):
        weapon_codes = [items.IRON_SWORD, items.ELVEN_BOW, items.EMBER_STAFF]
        weapon = self._catalog.create_weapon(Dice().pick(weapon_codes))
        return HauntedWeaponEnemy(weapon)

    def get_loot_table(self):
        return [items.KNIGHT_BLADE, items.BONE_BOW, items.CRYPT_MAIL]


# -------------------- Observer --------------------
@dataclass(frozen=True)
class GameEvent:
    event_type: str
    hero_name: str
    details: dict


class EventPublisher:
    def __init__(self):
        self._listeners = []

    def subscribe(self, listener):
        if listener not in self._listeners:
            self._listeners.append(listener)

    def publish(self, event: GameEvent):
        for listener in tuple(self._listeners):
            listener.on_event(event)


class AchievementTracker:
    def __init__(self):
        self.achievements = {}

    def on_event(self, event):
        earned = self.achievements.setdefault(event.hero_name, set())
        if event.event_type == "victory":
            earned.add("أول انتصار")
            if event.details.get("enemy_code") == "dragon":
                earned.add("قاتل التنين")
        if event.event_type == "level_up":
            earned.add("مخضرم")


class ExpeditionJournal:
    def __init__(self):
        self.entries = {}

    def on_event(self, event):
        self.entries.setdefault(event.hero_name, []).append(event.details)


# -------------------- Proxy --------------------
class FileHeroRepository:
    """JSON-backed storage for hero progress."""
    def __init__(self, path: Path, catalog: ItemCatalog):
        self.path = Path(path)
        self.catalog = catalog

    def find_all(self):
        if not self.path.exists():
            return []
        data = json.loads(self.path.read_text(encoding="utf-8") or "[]")
        return [self._from_dict(row) for row in data]

    def find_by_name(self, name):
        return next((h for h in self.find_all() if h.name == name), None)

    def save(self, hero):
        heroes = {h.name: h for h in self.find_all()}
        heroes[hero.name] = hero
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps([self._to_dict(h) for h in heroes.values()], ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    def _item_to_dict(self, item):
        return {"code": item.code, "enchantments": [e.code for e in item.enchantments]}

    def _item_from_dict(self, data):
        item = self.catalog.create(data["code"])
        available = {e.code: e for e in item.possible_enchantments()}
        for code in data.get("enchantments", []):
            if code in available:
                item.enchant(available[code])
        return item

    def _to_dict(self, hero):
        return {
            "name": hero.name, "class": hero.hero_class.code, "level": hero.level,
            "experience": hero.experience, "gold": hero.gold, "health": hero.health,
            "weapon": self._item_to_dict(hero.weapon), "armor": self._item_to_dict(hero.armor),
            "inventory": [self._item_to_dict(i) for i in hero.inventory]
        }

    def _from_dict(self, row):
        hero_class = HeroClass.by_code(row["class"])
        builder = (Hero.Builder().set_name(row["name"]).set_hero_class(hero_class)
                   .set_weapon(self._item_from_dict(row["weapon"]))
                   .set_armor(self._item_from_dict(row["armor"]))
                   .set_level(row["level"]).set_gold(row["gold"]))
        hero = builder.build()
        hero._experience = row.get("experience", 0)
        hero._health = min(row.get("health", hero.max_health), hero.max_health)
        hero._inventory = [self._item_from_dict(i) for i in row.get("inventory", [])]
        return hero


class CachingHeroRepository:
    """Proxy: lazy-loads heroes once and keeps the cache in sync on save."""
    def __init__(self, target: FileHeroRepository):
        self.target = target
        self._cache = None

    def _data(self):
        if self._cache is None:
            self._cache = {h.name: h for h in self.target.find_all()}
        return self._cache

    def find_all(self): return list(self._data().values())

    def find_by_name(self, name): return self._data().get(name)

    def save(self, hero):
        self.target.save(hero)
        self._data()[hero.name] = hero


# -------------------- Facade --------------------
class GameFacade:
    """One simple interface that wires all game subsystems together."""
    def __init__(self, save_path="saves/heroes.json"):
        self.catalog = items.default_catalog()
        self.locations = LocationRegistry([
            Forest(self.catalog), HauntedManor(self.catalog),
            Crypt(self.catalog), DragonLair(self.catalog)
        ])
        self.repository = CachingHeroRepository(FileHeroRepository(Path(save_path), self.catalog))
        self.merchant = Merchant(
            self.catalog,
            [items.IRON_SWORD, items.ELVEN_BOW, items.EMBER_STAFF,
             items.CHAINMAIL, items.PLATE_ARMOR]
        )
        self.events = EventPublisher()
        self.achievements = AchievementTracker()
        self.journal = ExpeditionJournal()
        self.events.subscribe(self.achievements)
        self.events.subscribe(self.journal)
        self.tactics = {
            "balanced": BalancedTactic(),
            "aggressive": AggressiveTactic(),
            "cautious": CautiousTactic()
        }

    def create_hero(self, name, class_code):
        if self.repository.find_by_name(name):
            raise ValueError("يوجد بطل بهذا الاسم")
        hero_class = HeroClass.by_code(class_code)
        hero = (Hero.Builder().set_name(name).set_hero_class(hero_class)
                .set_starter_kit(hero_class.get_starter_kit(self.catalog)).build())
        self.repository.save(hero)
        return hero

    def get_hero(self, name):
        hero = self.repository.find_by_name(name)
        if hero is None:
            raise ValueError("لم يتم العثور على البطل")
        return hero

    def get_heroes(self): return self.repository.find_all()

    # Public read operations used by the REST API. The terminal entry points
    # remain unchanged and continue to use the same game classes.
    def get_hero_classes(self):
        return list(HeroClass)

    def get_locations(self):
        return self.locations.get_all()

    def get_tactics(self):
        return list(self.tactics.values())

    def get_shop_items(self):
        return self.merchant.get_showcase()

    def get_journal(self, hero_name):
        self.get_hero(hero_name)  # distinguish an empty journal from an unknown hero
        return list(self.journal.entries.get(hero_name, []))

    def get_achievements(self, hero_name):
        self.get_hero(hero_name)
        return sorted(self.achievements.achievements.get(hero_name, set()))

    def buy(self, hero_name, item_code):
        hero = self.get_hero(hero_name)
        item = self.merchant.buy(hero, item_code)
        self.repository.save(hero)
        return item

    def sell(self, hero_name, inventory_index):
        hero = self.get_hero(hero_name)
        inventory = list(hero.inventory)
        if inventory_index < 0 or inventory_index >= len(inventory):
            raise IndexError("Индекс предмета в инвентаре вне диапазона")
        item = inventory[inventory_index]
        price = self.merchant.sell(hero, item)
        self.repository.save(hero)
        return item, price

    def equip(self, hero_name, inventory_index):
        hero = self.get_hero(hero_name)
        inventory = list(hero.inventory)
        if inventory_index < 0 or inventory_index >= len(inventory):
            raise IndexError("Индекс предмета в инвентаре вне диапазона")
        item = inventory[inventory_index]
        hero.equip(item)
        self.repository.save(hero)
        return item

    def explore(self, hero_name, location_code, tactic_code="balanced", seed=None):
        hero = self.get_hero(hero_name)
        location = self.locations.get(location_code)
        tactic = self.tactics[tactic_code]
        # One seed makes the expedition reproducible.
        if seed is None:
            seed = Dice().next_seed()
        Dice().reseed(seed)
        rng = random.Random(seed)
        # reset health before expedition, as in the original Lab 3 game
        hero.restore_health()
        enemy = location.create_enemy()
        if rng.random() < 0.45:
            modifier = rng.choice(["power", "armor", "double"])
            if modifier == "power": enemy = PowerfulEnemy(enemy)
            elif modifier == "armor": enemy = ArmoredEnemy(enemy)
            else: enemy = DoubleStrikeEnemy(enemy)
        report = run_battle(hero, enemy, tactic)
        if report.outcome == Outcome.VICTORY:
            xp = enemy.experience_reward
            gold = enemy.roll_gold_reward()
            hero.gain_experience(xp)
            hero.add_gold(gold)
            loot = None
            if rng.random() < 0.6:
                loot = self.catalog.create(rng.choice(location.get_loot_table()))
                hero.add_item(loot)
            self.events.publish(GameEvent("victory", hero.name, {
                "location": location_code, "enemy_code": enemy.code, "enemy": enemy.name
            }))
            if hero.level > 1:
                self.events.publish(GameEvent("level_up", hero.name, {"level": hero.level}))
            rewards = Rewards(xp, gold, loot, 0)
        else:
            lost = hero.gold // 2
            hero.spend_gold(lost)
            rewards = Rewards(0, -lost, None, 0)
            self.events.publish(GameEvent("defeat", hero.name, {
                "location": location_code, "enemy": enemy.name
            }))
        self.repository.save(hero)
        return ExpeditionReport(seed, location_code, report, rewards)


def run_battle(hero, enemy, tactic):
    """Battle loop with Strategy and the defense chain applied to both combatants."""
    events = []
    round_number = 0
    rng = random.Random()
    hero_chain = default_defense_chain()
    enemy_chain = default_defense_chain()
    while hero.is_alive() and enemy.is_alive() and round_number < 100:
        round_number += 1
        action = tactic.choose_action(round_number, hero, enemy)
        hit = hero.roll_damage()
        multiplier = 1.5 if action == Action.POWER else 1
        incoming_to_enemy = Damage(max(1, round(hit.damage * multiplier)))
        enemy_chain.handle(incoming_to_enemy, rng)
        dealt = enemy.receive_hit(incoming_to_enemy.amount) if not incoming_to_enemy.evaded else 0
        from .combat import BattleEvent, EventType, Side
        events.append(BattleEvent(round_number, EventType.CRITICAL_HIT if hit.critical else EventType.HIT,
                                  Side.HERO, Side.ENEMY, dealt, enemy.health))
        if enemy.is_alive():
            count = getattr(enemy, "attacks_per_turn", 1)
            for _ in range(count):
                if not hero.is_alive(): break
                incoming = enemy.roll_damage()
                incoming_amount = round(incoming.damage * 0.5) if action == Action.DEFEND else incoming.damage
                damage = Damage(incoming_amount)
                hero_chain.handle(damage, rng)
                actual = hero.receive_hit(damage.amount) if not damage.evaded else 0
                events.append(BattleEvent(round_number, EventType.HIT, Side.ENEMY, Side.HERO,
                                          actual, hero.health))
    from .combat import Participant
    return BattleReport(Participant.of(hero), Participant.of(enemy),
                        Outcome.VICTORY if hero.is_alive() else Outcome.DEFEAT, tuple(events))

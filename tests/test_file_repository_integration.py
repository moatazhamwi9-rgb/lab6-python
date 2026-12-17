"""Интеграционные тесты: настоящий FileHeroRepository + JSON + файловая система (без моков)."""
import json

import pytest

from rpg import items
from rpg.hero import Hero, HeroClass
from rpg.lab4 import CachingHeroRepository, FileHeroRepository


def make_hero(catalog, name="Артур"):
    return (Hero.Builder().set_name(name).set_hero_class(HeroClass.WARRIOR)
            .set_starter_kit(HeroClass.WARRIOR.get_starter_kit(catalog))
            .set_level(2).set_gold(175).build())


def test_new_repository_restores_saved_hero(tmp_path):
    catalog = items.default_catalog()
    file = tmp_path / "heroes.json"
    original = make_hero(catalog)
    original.gain_experience(35)
    original.receive_hit(20)
    sword = catalog.create(items.IRON_SWORD)
    sword.enchant(items.SHARP)
    original.add_item(sword)

    FileHeroRepository(file, catalog).save(original)
    restored = FileHeroRepository(file, items.default_catalog()).find_by_name("Артур")

    assert restored is not original
    assert restored.name == "Артур"
    assert restored.hero_class is HeroClass.WARRIOR
    assert restored.level == 2
    assert restored.experience == 35
    assert restored.gold == 175
    assert restored.health == original.health
    assert restored.weapon.code == original.weapon.code
    assert restored.armor.code == original.armor.code
    assert [i.code for i in restored.inventory] == [items.IRON_SWORD]
    assert restored.inventory[0].enchantments == (items.SHARP,)


def test_missing_file_means_empty_storage(tmp_path):
    repo = FileHeroRepository(tmp_path / "missing.json", items.default_catalog())

    assert repo.find_all() == []
    assert repo.find_by_name("Артур") is None


def test_save_same_name_overwrites_instead_of_duplicating(tmp_path):
    catalog = items.default_catalog()
    file = tmp_path / "heroes.json"
    repo = FileHeroRepository(file, catalog)
    hero = make_hero(catalog)
    repo.save(hero)
    hero.add_gold(100)

    repo.save(hero)

    assert len(json.loads(file.read_text(encoding="utf-8"))) == 1
    assert repo.find_by_name("Артур").gold == 275


def test_several_heroes_are_stored_together(tmp_path):
    catalog = items.default_catalog()
    repo = FileHeroRepository(tmp_path / "heroes.json", catalog)

    repo.save(make_hero(catalog, "Артур"))
    repo.save(make_hero(catalog, "Мерлин"))

    assert {h.name for h in repo.find_all()} == {"Артур", "Мерлин"}


def test_save_creates_missing_directories(tmp_path):
    catalog = items.default_catalog()
    file = tmp_path / "saves" / "nested" / "heroes.json"

    FileHeroRepository(file, catalog).save(make_hero(catalog))

    assert file.exists()


def test_proxy_over_real_file_repository_persists_to_disk(tmp_path):
    catalog = items.default_catalog()
    file = tmp_path / "heroes.json"
    cache = CachingHeroRepository(FileHeroRepository(file, catalog))

    cache.save(make_hero(catalog))
    fresh = CachingHeroRepository(FileHeroRepository(file, items.default_catalog()))

    assert fresh.find_by_name("Артур").gold == 175

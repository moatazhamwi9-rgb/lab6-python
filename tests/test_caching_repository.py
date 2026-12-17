"""Заместитель (структурный паттерн): rpg/lab4.py -> CachingHeroRepository.

Зависимость (FileHeroRepository) передаётся через конструктор, поэтому подменяем её моком.
Сам заместитель остаётся настоящим.
"""
from unittest.mock import Mock

import pytest

from rpg import items
from rpg.hero import Hero, HeroClass
from rpg.lab4 import CachingHeroRepository, FileHeroRepository


def make_hero(name="Артур"):
    catalog = items.default_catalog()
    return (Hero.Builder().set_name(name).set_hero_class(HeroClass.WARRIOR)
            .set_starter_kit(HeroClass.WARRIOR.get_starter_kit(catalog)).build())


@pytest.fixture
def storage():
    return Mock(spec=FileHeroRepository)


def test_storage_not_touched_before_first_read(storage):
    CachingHeroRepository(storage)

    storage.find_all.assert_not_called()
    storage.save.assert_not_called()


def test_two_lookups_read_storage_only_once(storage):
    hero = make_hero()
    storage.find_all.return_value = [hero]
    cache = CachingHeroRepository(storage)

    first = cache.find_by_name("Артур")
    second = cache.find_by_name("Артур")

    assert first is hero
    assert second is first
    storage.find_all.assert_called_once()


def test_missing_hero_does_not_trigger_reload(storage):
    storage.find_all.return_value = []
    cache = CachingHeroRepository(storage)

    assert cache.find_by_name("Никто") is None
    assert cache.find_by_name("Никто") is None

    storage.find_all.assert_called_once()


def test_find_all_is_served_from_cache(storage):
    heroes = [make_hero("А"), make_hero("Б")]
    storage.find_all.return_value = heroes
    cache = CachingHeroRepository(storage)

    cache.find_all()
    result = cache.find_all()

    assert result == heroes
    storage.find_all.assert_called_once()


def test_save_delegates_to_storage_and_updates_cache(storage):
    old = make_hero()
    storage.find_all.return_value = [old]
    cache = CachingHeroRepository(storage)
    assert cache.find_by_name("Артур") is old
    updated = make_hero()
    updated.add_gold(100)

    cache.save(updated)

    storage.save.assert_called_once_with(updated)
    assert cache.find_by_name("Артур") is updated
    storage.find_all.assert_called_once()  # повторного чтения хранилища не было


def test_save_new_hero_before_any_read_loads_storage_once(storage):
    storage.find_all.return_value = []
    cache = CachingHeroRepository(storage)
    hero = make_hero()

    cache.save(hero)

    storage.save.assert_called_once_with(hero)
    assert cache.find_by_name("Артур") is hero
    storage.find_all.assert_called_once()

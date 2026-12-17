"""Адаптер (структурный паттерн): rpg/lab4.py -> HauntedWeaponEnemy (Weapon -> Enemy)."""
from unittest.mock import Mock

from rpg import items
from rpg.combat import Hit
from rpg.items import Weapon
from rpg.lab4 import HauntedWeaponEnemy


def test_damage_comes_from_adapted_weapon():
    weapon = Mock(spec=Weapon)
    weapon.roll_damage.return_value = Hit(9, False)
    weapon.damage = 17
    weapon.price = 80
    weapon.code = "iron-sword"
    weapon.name = "Железный меч"
    enemy = HauntedWeaponEnemy(weapon)

    hit = enemy.roll_damage()

    assert hit == Hit(9, False)
    weapon.roll_damage.assert_called_once()


def test_stats_are_derived_from_real_weapon():
    sword = items.default_catalog().create_weapon(items.IRON_SWORD)  # урон 17, цена 80
    enemy = HauntedWeaponEnemy(sword)

    assert enemy.code == "haunted-iron-sword"
    assert enemy.max_health == 85           # max(45, 17 * 5)
    assert enemy.health == 85
    assert enemy.experience_reward == 40    # цена // 2


def test_weak_weapon_gets_minimum_health():
    sword = items.default_catalog().create_weapon(items.TRAINING_SWORD)  # урон 12 -> 60 > 45

    assert HauntedWeaponEnemy(sword).max_health == 60
    weak = Mock(spec=Weapon)
    weak.damage = 3
    assert HauntedWeaponEnemy(weak).max_health == 45


def test_receive_hit_reduces_health_and_enemy_dies():
    sword = items.default_catalog().create_weapon(items.IRON_SWORD)
    enemy = HauntedWeaponEnemy(sword)

    assert enemy.receive_hit(30) == 30
    assert enemy.health == 55
    assert enemy.is_alive()

    enemy.receive_hit(1000)
    assert enemy.health == 0
    assert not enemy.is_alive()


def test_receive_hit_deals_at_least_one_damage():
    enemy = HauntedWeaponEnemy(items.default_catalog().create_weapon(items.IRON_SWORD))

    assert enemy.receive_hit(0) == 1

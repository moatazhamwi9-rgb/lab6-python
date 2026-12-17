def item_to_dict(item):
    result = {
        "code": item.code,
        "name": item.name,
        "price": item.price,
        "description": item.description(),
        "enchantments": [e.name for e in item.enchantments],
        "type": item.__class__.__name__.lower(),
        "damage": None,
        "defense": None,
    }
    if hasattr(item, "damage"):
        result["damage"] = item.damage
    if hasattr(item, "defense"):
        result["defense"] = item.defense
    return result


def hero_to_dict(hero, service):
    return {
        "name": hero.name,
        "heroClassCode": hero.hero_class.code,
        "heroClassName": hero.hero_class.display_name,
        "level": hero.level,
        "experience": hero.experience,
        "experienceToNextLevel": hero.experience_to_next_level,
        "gold": hero.gold,
        "health": hero.health,
        "maxHealth": hero.max_health,
        "weapon": item_to_dict(hero.weapon),
        "armor": item_to_dict(hero.armor),
        "inventory": [item_to_dict(item) for item in hero.inventory],
        "achievements": service.get_achievements(hero.name),
    }


def participant_to_dict(participant):
    return {
        "code": participant.code,
        "name": participant.name,
        "maxHealth": participant.max_health,
    }


def expedition_to_dict(report, hero, service):
    return {
        "seed": report.seed,
        "locationCode": report.location_code,
        "battle": {
            "hero": participant_to_dict(report.battle.hero),
            "enemy": participant_to_dict(report.battle.enemy),
            "outcome": report.battle.outcome.value,
            "events": [
                {
                    "round": event.round,
                    "type": event.type.name.lower(),
                    "source": event.source.name.lower(),
                    "target": event.target.name.lower(),
                    "amount": event.amount,
                    "targetHealthAfter": event.target_health_after,
                }
                for event in report.battle.events
            ],
        },
        "rewards": {
            "experience": report.rewards.experience,
            "gold": report.rewards.gold,
            "loot": item_to_dict(report.rewards.loot) if report.rewards.loot else None,
            "levelsGained": report.rewards.levels_gained,
        },
        "hero": hero_to_dict(hero, service),
    }

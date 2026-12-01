import json
from math import hypot, isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile

from .first_puzzle import (
    BATH_KEY, FirstPuzzle, GALLERY_PATROLS, HALL_DISPLAY, HEIGHT, PATROLS, PORTALS, WATCHER_STARTS, WIDTH,
)
from .gallery import BATTERY_CAPACITY, FLASHLIGHT, GALLERY_PHOTO, PARTITION_WALLS, SPARE_BATTERY
from .opening import PHONE_ITEM
from .rear_exit import REAR_GATE, START_POINT


def monster_behavior(monster):
    return [monster.room, monster.active, monster.patrol_index, monster.wait_remaining]


def save_game(path, puzzle, show_hints):
    def actor_state(actor):
        return [actor.x, actor.y, *actor.facing, actor.animation_time, actor.moving]

    data = {
        'version': 11,
        'rear_latch_learned': puzzle.rear.latch.learned,
        'ending_complete': puzzle.rear.completed,
        'partition': puzzle.partition,
        'gallery_case_open': puzzle.gallery_case_open,
        'journal': puzzle.journal,
        'bath_unlocked': puzzle.bath_unlocked,
        'room': puzzle.room,
        'player': ([*START_POINT, 0, -1, 0, False]
                   if puzzle.in_rear_exit and puzzle.rear.latch.learned else actor_state(puzzle.player)),
        'watchers': [actor_state(watcher) for watcher in puzzle.watchers],
        'watcher_behavior': [monster_behavior(watcher) for watcher in puzzle.watchers],
        'gallery_monsters': [
            [actor_state(monster), monster_behavior(monster)] for monster in puzzle.gallery_monsters
        ],
        'solved': puzzle.solved,
        'flashlight': puzzle.flashlight,
        'battery_seconds': puzzle.battery_seconds,
        'spare_taken': puzzle.spare_taken,
        'items': puzzle.items,
        'show_hints': show_hints,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(data, file)
            file.close()
            temporary.replace(path)
        finally:
            file.close()
            temporary.unlink(missing_ok=True)


def restore_actor(actor, state):
    x, y, dx, dy, time, moving = state
    if not all(type(value) in (float, int) and isfinite(value) for value in (x, y, dx, dy, time)):
        raise ValueError('Invalid actor state')
    if not (0 <= x < WIDTH and 0 <= y < HEIGHT and time >= 0 and abs(hypot(dx, dy) - 1) < 0.001):
        raise ValueError('Invalid actor coordinates')
    if type(moving) is not bool:
        raise ValueError('Invalid animation state')
    actor.x, actor.y, actor.facing, actor.animation_time, actor.moving = x, y, (dx, dy), time, moving


def restore_monster_behavior(monster, patrol, state):
    room, active, index, wait = state
    if room not in PORTALS or type(active) is not bool or type(index) is not int:
        raise ValueError('Invalid monster behavior')
    if not 0 <= index < len(patrol) or type(wait) not in (int, float) or not isfinite(wait) or wait < 0:
        raise ValueError('Invalid monster patrol')
    monster.room, monster.active, monster.patrol_index, monster.wait_remaining = state


def restore_legacy_gallery(puzzle):
    player = puzzle.player
    for watcher, (room, x, y), patrol in zip(puzzle.watchers, WATCHER_STARTS, PATROLS):
        if watcher.room == 'upstairs':
            # The new gallery has its own monsters. Return followers from old saves to their home floor.
            watcher.room = room
            if puzzle.room == room and hypot(x - player.x, y - player.y) < 90:
                available = [(x, y), *((px, py) for patrol_room, px, py in patrol if patrol_room == room)]
                x, y = max(available, key=lambda point: hypot(point[0] - player.x, point[1] - player.y))
            watcher.x, watcher.y = x, y

    if puzzle.room == 'upstairs':
        for monster, patrol in zip(puzzle.gallery_monsters, GALLERY_PATROLS):
            if hypot(monster.x - player.x, monster.y - player.y) < 90:
                _, monster.x, monster.y = max(
                    patrol, key=lambda point: hypot(point[1] - player.x, point[2] - player.y),
                )
        puzzle.activate_room()


def move_from_obstacle(actor, rectangle, walls, occupied=()):
    if not actor.touches(actor.x, actor.y, (rectangle,)):
        return
    left, bottom, right, top = rectangle
    radius = actor.radius
    candidates = ((left - radius, actor.y), (right + radius, actor.y),
                  (actor.x, bottom - radius), (actor.x, top + radius))
    def distance(point):
        return hypot(point[0] - actor.x, point[1] - actor.y)

    def safe(x, y):
        return (not actor.touches(x, y, walls)
                and not any(abs(x - other.x) <= radius + other.radius
                            and abs(y - other.y) <= radius + other.radius for other in occupied))

    nearby = (point for point in sorted(candidates, key=distance) if safe(*point))
    destination = next(nearby, None)
    if destination is None:
        offsets = range(-120, 121, 4)
        surrounding = ((actor.x + dx, actor.y + dy) for dx in offsets for dy in offsets)
        destination = min((point for point in surrounding if safe(*point)), key=distance, default=None)
    if destination is None:
        raise ValueError('Saved actor overlaps a new fixture')
    actor.x, actor.y = destination
    actor.moving = False


def load_game(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('version') not in range(1, 12) or data.get('room') not in PORTALS:
        raise ValueError('Unsupported save file')

    puzzle = FirstPuzzle()
    puzzle.room = data['room']
    states = [data['player'], *data['watchers']]
    actors = [puzzle.player, *puzzle.watchers]
    if len(states) != len(actors):
        raise ValueError('Invalid actor count')
    for actor, state in zip(actors, states):
        restore_actor(actor, state)

    if data['version'] >= 2:
        behavior = data['watcher_behavior']
        if len(behavior) != len(puzzle.watchers):
            raise ValueError('Invalid Watcher count')
        for watcher, patrol, state in zip(puzzle.watchers, PATROLS, behavior):
            restore_monster_behavior(watcher, patrol, state)
    else:
        # Old saves kept every Watcher in the hall; keep those positions.
        for watcher in puzzle.watchers:
            watcher.room = 'hall'
            watcher.active = True

    if data['version'] >= 6:
        gallery_states = data['gallery_monsters']
        if len(gallery_states) != len(puzzle.gallery_monsters):
            raise ValueError('Invalid gallery monster count')
        for monster, patrol, (actor_data, behavior_data) in zip(
            puzzle.gallery_monsters, GALLERY_PATROLS, gallery_states,
        ):
            restore_actor(monster, actor_data)
            restore_monster_behavior(monster, patrol, behavior_data)
            if monster.room != 'upstairs' or monster.touches(monster.x, monster.y, puzzle.monster_walls(monster)):
                raise ValueError('Invalid gallery monster coordinates')
    else:
        restore_legacy_gallery(puzzle)

    for key in ('solved', 'flashlight', 'show_hints'):
        if type(data[key]) is not bool:
            raise ValueError('Invalid save option')
    items = data['items']
    if (not isinstance(items, list)
            or any(item not in ('Guest register', PHONE_ITEM, BATH_KEY, GALLERY_PHOTO, FLASHLIGHT, SPARE_BATTERY)
                   for item in items)
            or len(set(items)) != len(items)):
        raise ValueError('Invalid inventory')
    # Versions 1 and 2 allowed the player to enter the bathroom freely.
    bath_unlocked = data.get('bath_unlocked') if data['version'] >= 3 else True
    if type(bath_unlocked) is not bool:
        raise ValueError('Invalid bathroom lock state')
    puzzle.bath_unlocked = bath_unlocked
    puzzle.solved = data['solved']
    puzzle.items = items

    gallery_case_open = data.get('gallery_case_open') if data['version'] >= 5 else False
    if type(gallery_case_open) is not bool or (GALLERY_PHOTO in items and not gallery_case_open):
        raise ValueError('Invalid gallery case state')
    puzzle.gallery_case_open = gallery_case_open

    journal = data.get('journal') if data['version'] >= 4 else {}
    if not isinstance(journal, dict):
        raise ValueError('Invalid investigation journal')
    for key, entry in journal.items():
        if (not key or not isinstance(entry, list) or len(entry) != 3
                or not all(isinstance(field, str) and field for field in entry)
                or entry[0] not in PORTALS):
            raise ValueError('Invalid investigation entry')
        puzzle.journal[key] = tuple(entry)
    if data['version'] < 7:
        visited_gallery = (puzzle.room == 'upstairs' or puzzle.gallery_case_open
                           or any(monster.active for monster in puzzle.gallery_monsters)
                           or any(entry[0] == 'upstairs' for entry in puzzle.journal.values()))
        if visited_gallery and not puzzle.has_flashlight:
            puzzle.items.append(FLASHLIGHT)
    elif data['flashlight'] and not puzzle.has_flashlight:
        raise ValueError('Flashlight enabled without ownership')
    if data['version'] >= 8:
        charge = data.get('battery_seconds')
        if (type(charge) not in (int, float) or not isfinite(charge) or not 0 <= charge <= BATTERY_CAPACITY
                or (not puzzle.has_flashlight and charge > 0) or (data['flashlight'] and charge == 0)):
            raise ValueError('Invalid flashlight charge')
        puzzle.battery_seconds = charge
    elif puzzle.has_flashlight:
        puzzle.battery_seconds = BATTERY_CAPACITY
    puzzle.flashlight = puzzle.has_flashlight and data['flashlight']
    spare_taken = data.get('spare_taken') if data['version'] >= 9 else False
    if type(spare_taken) is not bool or (SPARE_BATTERY in items and not spare_taken):
        raise ValueError('Invalid spare battery state')
    puzzle.spare_taken = spare_taken
    if data['version'] >= 10:
        partition = data.get('partition')
        if type(partition) is not int or not 0 <= partition < len(PARTITION_WALLS):
            raise ValueError('Invalid gallery partition')
        puzzle.partition = partition
    elif puzzle.room == 'upstairs' or puzzle.gallery_case_open:
        puzzle.partition = 2

    if data['version'] >= 11:
        learned = data.get('rear_latch_learned')
        completed = data.get('ending_complete')
        if (type(learned) is not bool or type(completed) is not bool
                or (puzzle.has_join_note and not puzzle.gallery_case_open)
                or (puzzle.reunited and not puzzle.has_join_note)
                or (learned and not puzzle.reunited)
                or (completed and not learned)):
            raise ValueError('Invalid ending progress')
        puzzle.rear.latch.learned = learned
        puzzle.rear.completed = completed
        puzzle.reset_rear_exit()

    fixtures = {'hall': HALL_DISPLAY, 'upstairs': PARTITION_WALLS[puzzle.partition]}
    if puzzle.reunited:
        fixtures['kitchen'] = REAR_GATE
    if puzzle.room in fixtures:
        occupied = tuple(m for m in puzzle.monsters if m.active and m.room == puzzle.room)
        move_from_obstacle(puzzle.player, fixtures[puzzle.room], puzzle.walls, occupied)
    for monster in puzzle.monsters:
        if monster.room in fixtures:
            occupied = (puzzle.player,) if puzzle.room == monster.room and monster.active else ()
            move_from_obstacle(monster, fixtures[monster.room], puzzle.monster_walls(monster), occupied)
    return puzzle, data['show_hints']

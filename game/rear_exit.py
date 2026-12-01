from math import hypot

from .first_puzzle import FirstPuzzle, Monster, contains
from .gallery import FLASHLIGHT
from .rear_latch import RearLatchTrial


START_POINT = (736, 380)
LATCH_POINT = (748, 407)
WATCHER_START = (716, 525)
REAR_GATE = (670, 548, 722, 568)
REAR_THRESHOLD = (670, 546, 722, 557)
SIBLING_START = (744, 498)
SIBLING_THRESHOLD = (696, 550)
THREAT_LIMIT = 445
CROSSING_TIME = 0.9
RETREAT_TIME = 0.4


class RearExitPuzzle(FirstPuzzle):
    def __init__(self):
        super().__init__()
        self.items.append(FLASHLIGHT)
        self.latch = RearLatchTrial()
        self.retry()

    @property
    def at_latch(self):
        return (self.room == 'kitchen'
                and hypot(self.player.x - LATCH_POINT[0], self.player.y - LATCH_POINT[1]) <= 36)

    @property
    def watcher(self):
        return self.watchers[1]

    @property
    def sibling_outside(self):
        return self.crossing == 1.0

    @property
    def can_cross(self):
        return self.watcher.y <= THREAT_LIMIT and self.observed(self.watcher)

    def reset_attempt(self, active):
        self.watchers[1] = Monster(*WATCHER_START, 10, room='kitchen', active=active)
        self.latch.hold_panel(False, False)
        self.crossing = 0.0
        self.retreating = False
        self.escaped = False

    def retry(self):
        super().enter_room('kitchen', START_POINT)
        self.player.facing = (0, -1)
        self.player.moving = False
        self.player.animation_time = 0.0
        self.reset_attempt(self.latch.learned)

    def enter_room(self, room, arrival):
        old_room = self.room
        super().enter_room(room, arrival)
        if old_room != room and 'kitchen' in (old_room, room):
            self.reset_attempt(room == 'kitchen' and self.latch.learned)

    def walls_for(self, room):
        walls = super().walls_for(room)
        if room == 'kitchen' and not self.sibling_outside:
            return (*walls, REAR_GATE)
        return walls

    def hold_panel(self, pushing, pulling):
        self.latch.hold_panel(self.at_latch and pushing, self.at_latch and pulling)

    def test_latch(self):
        if not self.at_latch or self.latch.learned or not self.latch.test_latch():
            return False
        self.watcher.active = True
        return True

    def update(self, horizontal, vertical, turn_only, dt, transition=None):
        if self.escaped:
            return
        super().update(horizontal, vertical, turn_only, dt, transition)
        if self.caught or self.room != 'kitchen' or not self.watcher.active:
            return

        if self.sibling_outside:
            if contains(REAR_THRESHOLD, self.player.x, self.player.y):
                self.escaped = True
            return

        if self.retreating or (self.crossing > 0 and not self.can_cross):
            self.crossing = max(0.0, self.crossing - dt / RETREAT_TIME)
            self.retreating = self.crossing > 0
        elif self.can_cross:
            self.crossing = min(1.0, self.crossing + dt / CROSSING_TIME)

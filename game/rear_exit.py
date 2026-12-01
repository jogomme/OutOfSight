from dataclasses import dataclass, field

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

REAR_PATROL = (('kitchen', *WATCHER_START),)


@dataclass
class RearExitAttempt:
    latch: RearLatchTrial = field(default_factory=RearLatchTrial)
    crossing: float = 0.0
    retreating: bool = False
    escaped: bool = False
    completed: bool = False

    @property
    def sibling_outside(self):
        return self.crossing == 1.0

    def reset(self):
        self.latch.hold_panel(False, False)
        self.crossing = 0.0
        self.retreating = False
        self.escaped = False

    def update_crossing(self, can_cross, dt):
        if self.sibling_outside:
            return
        if self.retreating or (self.crossing > 0 and not can_cross):
            self.crossing = max(0.0, self.crossing - dt / RETREAT_TIME)
            self.retreating = self.crossing > 0
        elif can_cross:
            self.crossing = min(1.0, self.crossing + dt / CROSSING_TIME)

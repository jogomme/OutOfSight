from dataclasses import dataclass


@dataclass
class RearLatchTrial:
    learned: bool = False
    pressure: int = 0
    moved: bool = False

    def hold_panel(self, pushing, pulling):
        self.pressure = int(pushing) - int(pulling)
        if self.binds:
            self.moved = False

    @property
    def binds(self):
        return self.pressure != 1

    def test_latch(self):
        if self.binds:
            return False
        self.learned = True
        self.moved = True
        return True

from dataclasses import dataclass
from heapq import heappop, heappush
from math import cos, hypot, radians

from .ending import JOIN_NOTE, JOIN_NOTE_KEY, LOCKED_STORE, REUNION_KEY, STORE_POINT, STORE_RADIUS
from .gallery import (BATTERY_CAPACITY, BATTERY_DESK_RADIUS, BATTERY_DRAWER,
                      FLASHLIGHT, FLASHLIGHT_MOUNT, FLASHLIGHT_RADIUS, GALLERY_ARRIVAL,
                      GALLERY_CODE, GALLERY_INSPECTIONS, GALLERY_PHOTO, GALLERY_PHOTO_NOTE,
                      PARTITION_CONTROL, PARTITION_WALLS, PHOTO_CASE,
                      PHOTO_CASE_RADIUS, PRINT_LIST_KEY, SPARE_BATTERY)
from .navigation import next_waypoint
from .rear_exit import (LATCH_POINT, REAR_GATE, REAR_PATROL, REAR_THRESHOLD, START_POINT,
                        THREAT_LIMIT, WATCHER_START, RearExitAttempt)


WIDTH, HEIGHT = 800, 600
PLAYER_SPEED = 200
WATCHER_SPEED = 55
SHADE_SPEED = 46
SHADE_RETREAT_SPEED = 42
VIEW_DISTANCE = 430
VIEW_LIMIT = cos(radians(45))
PLATE = (500, 288, 572, 372)
DOOR_APPROACH = (726, 330)
DOOR = (744, 288, 768, 372)
CHASE_DISTANCE = 430
PATROL_WAIT = 1.2
WARDROBE = (660, 386, 768, 478)
WARDROBE_HANDLE = (660, 432)
BATH_DOOR = (586, 55, 660, 84)
BATH_KEY_POINT = (688, 363)
BATH_KEY = 'Bathroom key'
PLATE_OBSERVATION = '내가 발판을 밟자 귀빈실 문이 열렸다.'
HALL_DISPLAY = (236, 444, 298, 473)
HALL_GUIDE = (265, 421)
INSPECTIONS = {
    'upstairs': GALLERY_INSPECTIONS,
    'hall': (
        ((436, 60), 'entrance', '현관 손잡이', '문 닫힐 때 걸쇠가 걸렸어. 손잡이는 헛돌고… 이쪽으론 못 나가겠어.'),
        (HALL_GUIDE, 'hall_route', '1층 안내도',
         '전시대 앞에서 길이 갈라진다. 잔 두 개는 연회 식당, 쟁반 표식은 준비 주방이다.'),
        ((448, 152), 'footprints', '젖은 발자국', '젖은 발자국이 복도 안쪽으로 이어져. 누군가 빗속에서 들어왔나 봐.'),
    ),
    'dining': (
        ((406, 269), 'dining_table', '식탁', '잔이 여러 개 놓여 있어. 한 자리의 의자만 뒤로 밀려나 있네.'),
    ),
    'kitchen': (
        ((365, 268), 'repair_memo', '수리 메모', '공용 욕실 세면대 물 샘. 수리 전까지 잠가 둘 것. 젖은 열쇠는 안쪽 출입문 옆에 걸어 말릴 것.'),
    ),
    'bath': (
        ((511, 333), 'basin', '물받이', '세면대 밑에 놓인 대야에 물이 고여 있어.'),
        ((258, 400), 'toiletries', '세면도구', '지퍼백에 칫솔이랑 치약이 들어 있어. 동생 일행 것일까?'),
    ),
}
WATCHER_STARTS = (('dining', 746, 432), ('dining', 540, 460), ('bath', 350, 430))
PATROLS = (
    (('dining', 620, 432), ('hall', 460, 345)),
    (('dining', 540, 460), ('dining', 620, 280), ('kitchen', 570, 200)),
    (('bath', 350, 430), ('bath', 430, 185), ('hall', 620, 151)),
)
GALLERY_MONSTER_STARTS = (
    ('watcher', (290, 335), (32, 205, 370, 568)),
    ('shade', (690, 360), (410, 235, 768, 568)),
)
GALLERY_PATROLS = (
    (('upstairs', 290, 335), ('upstairs', 300, 430), ('upstairs', 105, 470)),
    (('upstairs', 690, 360), ('upstairs', 606, 292), ('upstairs', 445, 435)),
)
START = (436, 188)
FIRST_ENCOUNTER = (500, 245)

COMMON_WALLS = (
    (0, 0, 32, 600), (768, 0, 800, 600),
    (32, 0, 768, 32), (32, 568, 768, 600),
    (168, 32, 200, 248), (200, 216, 360, 248),
    (360, 400, 744, 432), (360, 32, 392, 264),
    (744, 32, 768, 288), (744, 372, 768, 568),
    HALL_DISPLAY,
)
ROOM_WALLS = (
    (0, 0, 32, 600), (768, 0, 800, 600),
    (32, 0, 768, 32), (32, 568, 768, 600),
    (32, 32, 56, 288), (32, 372, 56, 568),
    (536, 384, 696, 504),
)
EXIT = (32, 288, 56, 372)

BOUNDARY = COMMON_WALLS[:4]
ROOMS = {
    'dining': (*BOUNDARY, (250, 280, 550, 380)),
    'kitchen': (*BOUNDARY, (160, 450, 640, 530), (310, 270, 490, 333)),
    'bath': (*BOUNDARY, (520, 344, 700, 463), (210, 415, 280, 495)),
    'guest': ROOM_WALLS,
    'upstairs': (*BOUNDARY, (370, 32, 398, 202), (370, 302, 398, 568),
                 (115, 492, 315, 536), (520, 449, 700, 524), (490, 140, 647, 195)),
}
# Each portal stores its trigger, destination and corresponding arrival point.
PORTALS = {
    'hall': (
        ((235, 524, 321, 556), 'dining', (400, 100), '연회 식당'),
        ((647, 438, 731, 465), 'kitchen', (682, 300), '준비 주방'),
        (BATH_DOOR, 'bath', (400, 100), '공용 욕실'),
    ),
    'dining': (
        ((358, 43, 442, 75), 'hall', (278, 490), '접객 홀'),
        ((679, 278, 722, 355), 'kitchen', (130, 300), '준비 주방'),
    ),
    'kitchen': (
        ((53, 258, 95, 344), 'dining', (650, 315), '연회 식당'),
        ((712, 258, 746, 344), 'hall', (689, 496), '서비스 복도'),
    ),
    'bath': (((358, 43, 442, 75), 'hall', (623, 115), '서비스 복도'),),
    'guest': (((685, 173, 735, 258), 'upstairs', GALLERY_ARRIVAL, '2층 계단'),),
    'upstairs': (((92, 42, 172, 82), 'guest', (650, 215), '1층 귀빈실'),),
}


def contains(rect, x, y):
    left, bottom, right, top = rect
    return left <= x < right and bottom <= y < top


def intersects_segment(rect, x, y, dx, dy):
    near, far = 0.0, 1.0
    for start, change, low, high in (
        (x, dx, rect[0], rect[2]), (y, dy, rect[1], rect[3]),
    ):
        if change == 0:
            if start < low or start > high:
                return False
            continue
        enter, leave = sorted(((low - start) / change, (high - start) / change))
        near, far = max(near, enter), min(far, leave)
        if near > far:
            return False
    return True


@dataclass
class Actor:
    x: float
    y: float
    radius: int
    facing: tuple[float, float] = (1, 0)

    moving: bool = False
    animation_time: float = 0.0

    def move(self, dx, dy, distance, walls):
        old = (self.x, self.y)
        self.moving = False
        length = hypot(dx, dy)
        if not length:
            return

        self.facing = dx / length, dy / length
        # 축을 따로 검사해 모퉁이에서 벽을 따라 움직일 수 있게 합니다.
        next_x = self.x + self.facing[0] * distance
        next_y = self.y + self.facing[1] * distance
        if not self.touches(next_x, self.y, walls):
            self.x = next_x
        if not self.touches(self.x, next_y, walls):
            self.y = next_y
        self.moving = old != (self.x, self.y)

    def touches(self, x, y, walls):
        radius = self.radius
        return any(
            x + radius > left and x - radius < right
            and y + radius > bottom and y - radius < top
            for left, bottom, right, top in walls
        )


@dataclass
class Monster(Actor):
    room: str = 'hall'
    active: bool = False
    kind: str = 'watcher'
    territory: tuple[int, int, int, int] | None = None
    patrol_index: int = 0
    wait_remaining: float = 0.0
    waypoint: tuple[float, float] | None = None
    route_remaining: float = 0.0
    route_goal: tuple | None = None


def portal_center(rect):
    left, bottom, right, top = rect
    return (left + right) / 2, (bottom + top) / 2


class FirstPuzzle:
    def __init__(self):
        self.player = Actor(*START, 12)
        self.watchers = [Monster(x, y, 10, room=room) for room, x, y in WATCHER_STARTS]
        self.gallery_monsters = self.spawn_gallery_monsters()
        self.room = 'hall'
        self.solved = False
        self.flashlight = False
        self.battery_seconds = 0.0
        self.spare_taken = False
        self.items = []
        self.journal = {}
        self.bath_unlocked = False
        self.gallery_case_open = False
        self.partition = 0
        self.rear = RearExitAttempt()
        self.reset_rear_exit()

    @staticmethod
    def spawn_gallery_monsters():
        return [
            Monster(*position, 10, room='upstairs', kind=kind, territory=territory)
            for kind, position, territory in GALLERY_MONSTER_STARTS
        ]

    def retry_gallery(self):
        if self.room != 'upstairs' or not self.has_flashlight:
            return False
        self.gallery_monsters = self.spawn_gallery_monsters()
        self.gallery_case_open = False
        self.partition = 0
        self.spare_taken = False
        self.items = [item for item in self.items if item not in (GALLERY_PHOTO, SPARE_BATTERY)]
        self.journal = {
            key: entry for key, entry in self.journal.items()
            if (entry[0] != 'upstairs' or key == 'flashlight_mount') and key != REUNION_KEY
        }
        self.rear = RearExitAttempt()
        self.reset_rear_exit()
        self.flashlight = False
        self.battery_seconds = BATTERY_CAPACITY
        self.player = Actor(*GALLERY_ARRIVAL, self.player.radius, (0, 1))
        self.activate_room()
        return True

    @property
    def wardrobe_open(self):
        # The first Watcher's activation is already persisted in the save.
        return self.watchers[0].active

    @property
    def in_rear_exit(self):
        return self.room == 'kitchen' and self.reunited

    @property
    def at_rear_latch(self):
        return (self.in_rear_exit
                and hypot(self.player.x - LATCH_POINT[0], self.player.y - LATCH_POINT[1]) <= 36)

    def hold_rear_panel(self, pushing, pulling):
        self.rear.latch.hold_panel(self.at_rear_latch and pushing, self.at_rear_latch and pulling)

    def test_rear_latch(self):
        if not self.at_rear_latch or self.rear.latch.learned or not self.rear.latch.test_latch():
            return False
        self.rear_watcher.active = True
        return True

    def reset_rear_exit(self):
        self.rear.reset()
        self.rear_watcher = Monster(*WATCHER_START, 10, room='kitchen', active=self.rear.latch.learned)

    def retry_rear_exit(self):
        if not self.reunited:
            return False
        self.enter_room('kitchen', START_POINT)
        self.player.facing = (0, -1)
        self.player.moving = False
        self.player.animation_time = 0.0
        self.reset_rear_exit()
        return True

    @property
    def monsters(self):
        if self.in_rear_exit:
            return (self.rear_watcher,)
        return (*self.watchers, *self.gallery_monsters)

    def activate_room(self):
        if self.room == 'upstairs':
            for monster in self.gallery_monsters:
                monster.active = True
        elif self.solved:
            for watcher, (room, _, _) in zip(self.watchers[1:], WATCHER_STARTS[1:]):
                if room == self.room:
                    watcher.active = True

    @property
    def in_guest_room(self):
        return self.room == 'guest'

    @property
    def door_open(self):
        if self.room == 'hall' and contains(PLATE, self.player.x, self.player.y):
            return True
        return any(watcher.active and watcher.room == 'hall' and contains(PLATE, watcher.x, watcher.y)
                   for watcher in self.watchers)

    @property
    def walls(self):
        return self.walls_for(self.room)

    def walls_for(self, room):
        if room == 'upstairs':
            return (*ROOMS[room], PARTITION_WALLS[self.partition])
        if room == 'kitchen' and self.reunited and not self.rear.sibling_outside:
            return (*ROOMS[room], REAR_GATE)
        if room == 'dining' and not self.wardrobe_open:
            return (*ROOMS[room], WARDROBE)
        if room != 'hall':
            return ROOMS[room]
        return COMMON_WALLS if self.door_open else (*COMMON_WALLS, DOOR)

    def exits(self, room):
        if room == 'guest':
            return (*PORTALS[room], (EXIT, 'hall', (712, 330), '서비스 복도'))
        portals = PORTALS[room]
        if room == 'hall':
            if not self.bath_unlocked:
                portals = tuple(link for link in portals if link[1] != 'bath')
            if self.door_open:
                portals = (*portals, ((732, 300, 748, 360), 'guest', (88, 330), '귀빈실'))
        return portals

    def light_at(self, x, y, walls=None):
        dx, dy = x - self.player.x, y - self.player.y
        distance = hypot(dx, dy)
        facing_x, facing_y = self.player.facing
        dot = dx * facing_x + dy * facing_y
        if distance > VIEW_DISTANCE or any(
            intersects_segment(wall, self.player.x, self.player.y, dx, dy)
            for wall in (self.walls if walls is None else walls)
        ):
            return 0
        if dot >= distance * VIEW_LIMIT:
            return 2
        if distance <= 90 or dot >= distance * 0.58:
            return 1
        return 0

    def observed(self, monster):
        return monster.room == self.room and self.light_at(monster.x, monster.y) == 2

    @property
    def has_flashlight(self):
        return FLASHLIGHT in self.items

    def toggle_flashlight(self):
        if self.has_flashlight and self.battery_seconds > 0:
            self.flashlight = not self.flashlight

    @property
    def at_flashlight_mount(self):
        return (self.room == 'upstairs'
                and hypot(self.player.x - FLASHLIGHT_MOUNT[0], self.player.y - FLASHLIGHT_MOUNT[1])
                <= FLASHLIGHT_RADIUS)

    @property
    def at_battery_desk(self):
        return (self.room == 'upstairs'
                and hypot(self.player.x - BATTERY_DRAWER[0], self.player.y - BATTERY_DRAWER[1])
                <= BATTERY_DESK_RADIUS)

    @property
    def can_replace_battery(self):
        return self.has_flashlight and SPARE_BATTERY in self.items and self.battery_seconds < BATTERY_CAPACITY

    def replace_battery(self):
        if not self.can_replace_battery:
            return False
        self.items.remove(SPARE_BATTERY)
        self.battery_seconds = BATTERY_CAPACITY
        return True

    def shade_lit(self, monster):
        return monster.kind == 'shade' and self.flashlight and self.observed(monster)

    def monster_walls(self, monster):
        walls = self.walls_for(monster.room)
        if monster.territory is None:
            return walls
        left, bottom, right, top = monster.territory
        # Gallery monsters patrol on their side of the partition and away from the landing and drawer.
        return (*walls, (0, 0, left, HEIGHT), (right, 0, WIDTH, HEIGHT),
                (left, 0, right, bottom), (left, top, right, HEIGHT))

    def repel_shade(self, shade, dt):
        dx, dy = shade.x - self.player.x, shade.y - self.player.y
        shade.route_remaining = 0
        shade.animation_time += dt
        shade.move(dx, dy, SHADE_RETREAT_SPEED * dt, self.monster_walls(shade))
        shade.facing = (-shade.facing[0], -shade.facing[1])
        if shade.moving and 'shade_light' not in self.journal:
            self.record_inspection('shade_light', '빛에 물러난 그림자', '손전등 빛이 닿자 그림자가 뒤로 물러났다.')

    def record_inspection(self, key, title, message):
        self.journal[key] = (self.room, title, message)
        return message

    @property
    def at_partition(self):
        return (self.room == 'upstairs'
                and hypot(self.player.x - PARTITION_CONTROL[0], self.player.y - PARTITION_CONTROL[1]) <= 37)

    @property
    def next_partition(self):
        return 1 if self.partition in (0, 2) else 2

    def move_partition(self):
        target = self.next_partition
        wall = PARTITION_WALLS[target]
        if any(actor.touches(actor.x, actor.y, (wall,)) for actor in (self.player, *self.gallery_monsters)):
            return '옮길 자리가 막혀 있다. 칸막이 위치는 그대로다.'
        self.partition = target
        return '칸막이를 옮겼다.'

    @property
    def at_gallery_case(self):
        x, y = self.player.x, self.player.y
        return self.room == 'upstairs' and hypot(x - PHOTO_CASE[0], y - PHOTO_CASE[1]) <= PHOTO_CASE_RADIUS

    def unlock_gallery_case(self, code):
        if not self.at_gallery_case or self.gallery_case_open or code != GALLERY_CODE:
            return False
        self.gallery_case_open = True
        self.record_inspection('gallery_case', '사진 보관함', '번호를 맞춰 사진 보관함을 열었다.')
        return True

    @property
    def at_store(self):
        return (self.room == 'kitchen'
                and hypot(self.player.x - STORE_POINT[0], self.player.y - STORE_POINT[1]) <= STORE_RADIUS)

    @property
    def has_join_note(self):
        return JOIN_NOTE_KEY in self.journal

    @property
    def reunited(self):
        return REUNION_KEY in self.journal

    def read_join_note(self):
        if self.at_gallery_case and self.gallery_case_open:
            self.record_inspection(JOIN_NOTE_KEY, '동생의 합류 쪽지', JOIN_NOTE)

    def interact(self):
        x, y = self.player.x, self.player.y
        if self.at_store:
            if self.reunited:
                return '동생과 재회한 보관실이다.'
            if not self.has_join_note:
                return self.record_inspection('store_door', '보관실 문', LOCKED_STORE)
        if self.at_gallery_case:
            if not self.gallery_case_open:
                return self.record_inspection(
                    'gallery_case', '사진 보관함', '촬영 장소 번호 한 자리 뒤에 인화 원본 번호 두 자리를 입력하세요.',
                )
            if GALLERY_PHOTO not in self.items:
                self.items.append(GALLERY_PHOTO)
            return self.record_inspection('gallery_photo', '갤러리 방문 사진', GALLERY_PHOTO_NOTE)
        if self.at_flashlight_mount and not self.has_flashlight:
            self.items.append(FLASHLIGHT)
            self.battery_seconds = BATTERY_CAPACITY
            return self.record_inspection(
                'flashlight_mount', '비상 손전등',
                '정전 시 사용. 예비 건전지는 안내 데스크 서랍에 있다고 적혀 있어. [F]로 켜고 끌 수 있어.',
            )
        if self.at_battery_desk:
            if self.spare_taken:
                return '안내 데스크 서랍은 비어 있어.'
            self.spare_taken = True
            self.items.append(SPARE_BATTERY)
            return self.record_inspection(
                'battery_desk', '안내 데스크 서랍',
                '예비 건전지 한 세트가 들어 있어. 소지품에서 교체할 수 있겠다.',
            )
        if (self.room == 'dining' and not self.wardrobe_open
                and x < WARDROBE_HANDLE[0] and hypot(x - WARDROBE_HANDLE[0], y - WARDROBE_HANDLE[1]) <= 62):
            watcher = self.watchers[0]
            watcher.active = True
            self.player.move(watcher.x - x, watcher.y - y, 0, self.walls)
            return self.record_inspection('wardrobe', '식당 옷장', '안에… 누가 서 있어. 미동도 없어.')
        if self.in_guest_room and hypot(x - 422, y - 336) <= 48:
            if 'Guest register' not in self.items:
                self.items.append('Guest register')
            return self.record_inspection(
                'guest_register', '방문 기록부',
                '기록부에 10월 18일 · 2층 갤러리 안내라고 적혀 있어. 어제네… 위층도 찾아봐야겠어.',
            )
        if self.room == 'hall' and hypot(x - 736, y - 330) <= 62:
            message = ('잠금쇠가 내려가 있어.' if self.door_open
                       else '문 아래 금속 띠가 바닥 쪽으로 이어져 있어.')
            return self.record_inspection('guest_door', '귀빈실 문', message)
        if self.room == 'hall' and hypot(x - 536, y - 330) <= 62:
            message = '발판 옆 금속 띠가 문틀 아래로 이어져 있어.'
            if self.journal.get('plate', (None, None, None))[2] == PLATE_OBSERVATION:
                message = PLATE_OBSERVATION
            return self.record_inspection('plate', '압력 발판', message)
        if self.room == 'hall' and hypot(x - 623, y - 70) <= 54:
            message = '공용 욕실 문이 잠겨 있어. 직원이 쓰는 열쇠가 어디엔가 있을까?'
            if self.bath_unlocked:
                message = '공용 욕실의 잠금쇠가 풀려 있어.'
            elif BATH_KEY in self.items:
                self.bath_unlocked = True
                message = '열쇠로 공용 욕실 문을 열었다.'
            return self.record_inspection('bath_door', '공용 욕실 문', message)
        if self.room == 'kitchen' and hypot(x - BATH_KEY_POINT[0], y - BATH_KEY_POINT[1]) <= 49:
            if BATH_KEY not in self.items:
                self.items.append(BATH_KEY)
                return self.record_inspection(
                    'key_hook', '열쇠 고리', '고리에 열쇠가 걸려 있어. 표찰에 공용 욕실이라고 쓰여 있다.',
                )
            self.record_inspection('key_hook', '열쇠 고리', '문 옆 고리에서 공용 욕실 열쇠를 챙겼다.')
            return '열쇠를 챙겼던 빈 고리다.'
        for point, key, title, message in INSPECTIONS.get(self.room, ()):
            if hypot(x - point[0], y - point[1]) <= 43:
                if key == PRINT_LIST_KEY and self.light_at(*point) != 2:
                    return '전시대 쪽을 바라보면 인화 목록을 읽을 수 있을 것 같아.'
                return self.record_inspection(key, title, message)
        return '근처에 조사할 건 없는 것 같아.'

    @property
    def caught(self):
        player = self.player
        return any(
            watcher.active and watcher.room == self.room
            and abs(player.x - watcher.x) <= player.radius + watcher.radius
            and abs(player.y - watcher.y) <= player.radius + watcher.radius
            for watcher in self.monsters
        )

    def update(self, horizontal, vertical, turn_only, dt, transition=None):
        if self.caught or self.rear.escaped:
            return
        if self.flashlight:
            self.battery_seconds = max(0.0, self.battery_seconds - dt)
            if self.battery_seconds == 0:
                self.flashlight = False
        door_was_closed = self.room == 'hall' and not self.door_open
        self.player.move(horizontal, vertical, 0 if turn_only else PLAYER_SPEED * dt, self.walls)
        if door_was_closed and contains(PLATE, self.player.x, self.player.y):
            self.record_inspection('plate', '압력 발판', PLATE_OBSERVATION)

        self.player.animation_time += dt
        if self.caught:
            return
        for trigger, room, arrival, _ in self.exits(self.room):
            if contains(trigger, self.player.x, self.player.y):
                if transition is not None:
                    transition(lambda: self.enter_room(room, arrival))
                    return
                self.enter_room(room, arrival)
                break

        patrols = (REAR_PATROL,) if self.in_rear_exit else (*PATROLS, *GALLERY_PATROLS)
        for monster, patrol in zip(self.monsters, patrols):
            if self.caught:
                return
            self.update_monster(monster, patrol, dt)

        if self.in_rear_exit and self.rear.latch.learned and not self.caught:
            can_cross = self.rear_watcher.y <= THREAT_LIMIT and self.observed(self.rear_watcher)
            self.rear.update_crossing(can_cross, dt)
            if self.rear.sibling_outside and contains(REAR_THRESHOLD, self.player.x, self.player.y):
                self.rear.escaped = True

    def enter_room(self, room, arrival):
        if room != self.room and 'kitchen' in (room, self.room) and self.reunited:
            self.reset_rear_exit()
        self.room = room
        self.player.x, self.player.y = arrival
        self.solved |= room == 'guest'
        self.activate_room()

    def route_to(self, watcher, room, target):
        origin = (watcher.x, watcher.y)
        if watcher.room == room:
            return hypot(target[0] - origin[0], target[1] - origin[1]), target, None

        # Room distances follow door links. Local obstacle avoidance is handled by A*.
        frontier = [(0.0, watcher.room, origin, None)]
        best = {(watcher.room, origin): 0.0}
        result = (float('inf'), None, None)
        while frontier:
            cost, current, point, first = heappop(frontier)
            if cost >= result[0]:
                break
            if current == room:
                distance = cost + hypot(target[0] - point[0], target[1] - point[1])
                if distance < result[0]:
                    result = distance, portal_center(first[0]), first
                continue
            for link in self.exits(current):
                trigger, destination, arrival, _ = link
                if destination == 'upstairs':
                    continue
                center = portal_center(trigger)
                distance = cost + hypot(center[0] - point[0], center[1] - point[1]) + 1
                key = destination, arrival
                if distance < best.get(key, float('inf')):
                    best[key] = distance
                    heappush(frontier, (distance, destination, arrival, first or link))
        return result

    def update_monster(self, monster, patrol, dt):
        if not monster.active or (monster.territory is not None and self.room != monster.room):
            return
        if monster.kind == 'watcher' and self.observed(monster):
            monster.route_remaining = 0
            return
        if self.shade_lit(monster):
            self.repel_shade(monster, dt)
            return

        target = (self.player.x, self.player.y)
        distance, goal, portal = self.route_to(monster, self.room, target)
        chasing = distance <= CHASE_DISTANCE and (
            monster.territory is None or contains(monster.territory, *target)
        )
        if not chasing:
            if monster.wait_remaining > 0:
                monster.wait_remaining = max(0, monster.wait_remaining - dt)
                monster.moving = False
                monster.animation_time += dt
                return
            room, x, y = patrol[monster.patrol_index]
            _, goal, portal = self.route_to(monster, room, (x, y))
            if monster.room == room and hypot(x - monster.x, y - monster.y) < 1:
                monster.patrol_index = (monster.patrol_index + 1) % len(patrol)
                monster.wait_remaining = PATROL_WAIT
                goal = None

        monster.animation_time += dt
        monster.moving = False
        if goal is None:
            return

        walls = self.monster_walls(monster)
        route_goal = (monster.room, portal, walls, chasing, None if chasing else goal)
        monster.route_remaining -= dt
        if monster.route_remaining <= 0 or monster.route_goal != route_goal:
            monster.waypoint = next_waypoint(monster, goal, walls, WIDTH, HEIGHT, intersects_segment)
            monster.route_remaining = 0.15
            monster.route_goal = route_goal

        if monster.waypoint is not None:
            dx, dy = monster.waypoint[0] - monster.x, monster.waypoint[1] - monster.y
            speed = SHADE_SPEED if monster.kind == 'shade' else WATCHER_SPEED
            step = min(speed * dt, hypot(dx, dy))
            if chasing and portal is None:
                step = min(step, max(0, distance - monster.radius - self.player.radius))
            if step:
                monster.move(dx, dy, step, walls)

        if portal is not None and contains(portal[0], monster.x, monster.y):
            _, destination, arrival, _ = portal
            reach = monster.radius + self.player.radius
            if (destination == self.room and abs(arrival[0] - self.player.x) <= reach
                    and abs(arrival[1] - self.player.y) <= reach):
                # The arrival point is a shared doorway, so give the player room to step aside.
                return
            monster.room = destination
            monster.x, monster.y = arrival
            monster.route_remaining = 0

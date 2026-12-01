from ctypes import byref, c_int
from math import ceil, cos, hypot, sin, tau
from pathlib import Path

import pico2d as canvas
from pico2d import pico2d as sdl

from .dialogue import wrap_text
from .ending import JOIN_NOTE, STORE_POINT, YARD_WALK_TIME
from .gallery import (BATTERY_CAPACITY, BATTERY_DESK, BATTERY_DRAWER, BATTERY_LOW, BATTERY_SWAP_HOLD,
                      FLASHLIGHT, FLASHLIGHT_MOUNT, GALLERY_INSPECTIONS, GALLERY_PHOTO,
                      GALLERY_PHOTO_NOTE, PARTITION_CONTROL, PARTITION_LABELS, PARTITION_WALLS,
                      PHOTO_CASE, PHOTO_CASE_RADIUS, PRINT_LIST_KEY,
                      SPARE_BATTERY, VISIT_DAY)
from .opening import DOORBELL, DOOR_SLAM_LINE, PHONE, PHONE_ITEM, THUNDER_LINE, WINDOW
from .lighting import Lighting
from .rear_exit import LATCH_POINT, REAR_GATE, SIBLING_START, SIBLING_THRESHOLD

from .first_puzzle import (Actor, BATH_DOOR, BATH_KEY, BATH_KEY_POINT, COMMON_WALLS, DOOR,
                           DOOR_APPROACH, EXIT, HALL_DISPLAY, HALL_GUIDE, HEIGHT, INSPECTIONS, PLATE, PORTALS,
                           WARDROBE, WARDROBE_HANDLE, WIDTH)


ASSETS = Path(__file__).resolve().parent
OPENING_ART = ASSETS / 'art' / 'opening'
INK = (236, 222, 190)
SKIP_BUTTON = (666, 546, 780, 581)
PORTRAITS = {'동생': 'sibling', '동생 · 문자': 'sibling', '자동 안내 음성': 'voicemail',
             '전화 연결음': 'voicemail', '구조 접수': 'voicemail'}
ITEM_LABELS = {
    'Guest register': '방문 기록부', PHONE_ITEM: '동생의 휴대전화',
    BATH_KEY: '공용 욕실 열쇠', GALLERY_PHOTO: '갤러리 방문 사진', FLASHLIGHT: '손전등',
    SPARE_BATTERY: '예비 건전지 1세트',
}
ROOM_LABELS = {
    'hall': '별장 1층', 'dining': '연회 식당', 'kitchen': '준비 주방',
    'bath': '공용 욕실', 'guest': '귀빈실', 'upstairs': '별장 2층 · 갤러리',
}


class GameView:
    def __init__(self):
        self.images = {}
        self.fonts = {}
        self.lighting = Lighting()
        self.sounds = {}
        self.watcher_channel = -1
        self.dialogue_layout = None

    def image(self, path):
        if path not in self.images:
            self.images[path] = canvas.load_image(str(path))
        return self.images[path]

    def font(self, size):
        if size not in self.fonts:
            font = Path(canvas.__file__).parent / 'data' / 'ConsolaMalgun.ttf'
            self.fonts[size] = canvas.load_font(str(font), size)
        return self.fonts[size]

    def text(self, x, y, message, size=18):
        self.font(size).draw(x, y, message, INK)

    def text_width(self, message, size):
        width, height = c_int(), c_int()
        sdl.TTF_SizeUTF8(self.font(size).font, message.encode('utf-8'), byref(width), byref(height))
        return width.value

    def draw(self, scene):
        if scene.screen == 'ending_yard':
            self.draw_ending_yard(scene)
            return
        if scene.screen == 'completed':
            canvas.draw_rectangle(0, 0, WIDTH, HEIGHT, 12, 14, 18, filled=True)
            self.text(62, 447, 'OUT OF SIGHT', 48)
            self.text(65, 387, '별장을 빠져나와 구조를 요청했다.', 24)
            self.draw_buttons(scene)
            if scene.message:
                self.text(62, 42, scene.message, 16)
            return
        if scene.screen == 'opening':
            self.draw_opening(scene.opening)
            if scene.opening.dialogue and not scene.opening.cue_remaining:
                canvas.draw_rectangle(*SKIP_BUTTON, 22, 25, 31, filled=True)
                canvas.draw_rectangle(*SKIP_BUTTON, 165, 130, 92)
                self.text(682, 564, '건너뛰기', 17)
            return
        if scene.screen in ('play', 'gallery_lock', 'gallery_case', 'gallery_photo', 'gallery_note', 'knocking'):
            self.draw_play(scene)
            if scene.screen == 'knocking':
                canvas.draw_rectangle(43, 25, 265, 67, 20, 22, 27, filled=True)
                self.text(56, 46, '똑  ' * scene.knocks, 22)
            elif scene.screen == 'gallery_lock':
                self.draw_gallery_lock(scene)
            elif scene.screen == 'gallery_photo':
                self.draw_gallery_photo_card()
            elif scene.screen in ('gallery_case', 'gallery_note'):
                self.draw_gallery_contents(scene.screen)
            if scene.screen not in ('play', 'knocking'):
                self.draw_buttons(scene)
            return

        backdrop = {
            'pause': 'settings', 'slots': 'title', 'confirm_slot': 'title', 'journal': 'inventory',
            'confirm_gallery_retry': 'settings', 'confirm_battery_swap': 'inventory',
            'confirm_rear_save': 'settings',
        }.get(scene.screen, scene.screen)
        self.image(ASSETS / 'art' / f'{backdrop}.png').draw(400, 300, WIDTH, HEIGHT)
        title = {
            'title': 'OUT OF SIGHT', 'pause': '일시 정지',
            'inventory': '소지품', 'journal': '조사 기록', 'settings': '설정', 'game_over': 'GAME OVER',
            'slots': '저장 슬롯 선택', 'confirm_slot': '저장 슬롯 확인',
            'confirm_gallery_retry': '2층부터 다시 시도', 'confirm_battery_swap': '건전지 교체',
            'confirm_rear_save': '후문 재개 지점 저장',
        }[scene.screen]
        if scene.screen == 'game_over':
            self.text(267, 350, title, 54)
        else:
            self.text(62, 447, title, 48)
        if scene.screen == 'confirm_gallery_retry':
            self.text(62, 405, '사진, 보관함, 2층 조사 기록과 예비 건전지 상태가 초기화됩니다.', 18)
            self.text(62, 378, '손전등은 완충 상태로 제공되며 1층 진행은 유지됩니다.', 18)
            self.text(62, 351, '저장 슬롯은 지금 덮어쓰지 않습니다.', 18)
        if scene.screen == 'confirm_rear_save':
            self.text(62, 405, '걸쇠 시험을 마친 지점부터 이어집니다.', 18)
            self.text(62, 375, '남은 배터리와 예비 건전지는 현재 상태로 저장됩니다.', 18)
        if scene.screen == 'confirm_battery_swap':
            self.text(62, 392, '예비 건전지 한 세트를 사용합니다. 기존 잔량은 사라집니다.', 18)
        if scene.screen == 'inventory':
            items = [ITEM_LABELS[item] for item in scene.puzzle.items]
            for index, item in enumerate(items):
                self.text(66, 359 - index * 36, item, 22)
        if scene.screen == 'journal':
            self.draw_journal(scene)
        self.draw_buttons(scene)
        if scene.message:
            self.text(62, 42, scene.message)

    def draw_ending_yard(self, scene):
        self.image(ASSETS / 'art' / 'ending_yard.png').draw(400, 300, WIDTH, HEIGHT)
        progress = min(1.0, scene.yard_elapsed / YARD_WALK_TIME)
        moving = progress < 1
        player = Actor(550 - 91 * progress, 347 - 100 * progress, 12, (0, -1), moving, scene.yard_elapsed)
        sibling = Actor(526 - 121 * progress, 330 - 95 * progress, 12, (0, -1), moving, scene.yard_elapsed)
        self.draw_actor(player, 'protagonist', 62)
        self.draw_actor(sibling, 'protagonist', 57, tint=(144, 201, 223))
        if not scene.thought and not moving and scene.fade_elapsed is None:
            canvas.draw_rectangle(24, 27, 205, 69, 19, 22, 28, filled=True)
            self.text(39, 48, 'E 구조 요청', 19)

    def draw_buttons(self, scene):
        for rectangle, label, _ in scene.buttons():
            canvas.draw_rectangle(*rectangle, 23, 27, 32, filled=True)
            canvas.draw_rectangle(*rectangle, 136, 109, 74)
            self.text(rectangle[0] + 13, rectangle[1] + 20, label)

    def draw_gallery_contents(self, screen):
        canvas.draw_rectangle(50, 68, 750, 524, 19, 22, 28, filled=True)
        canvas.draw_rectangle(50, 68, 750, 524, 165, 130, 92)
        if screen == 'gallery_case':
            self.text(75, 476, '열린 사진 보관함', 31)
            self.draw_photo_print(212, 399, 117, 78)
            canvas.draw_rectangle(551, 379, 608, 428, 170, 149, 105, filled=True)
            canvas.draw_line(556, 421, 603, 382, 104, 88, 71)
        else:
            self.text(75, 476, '동생의 합류 쪽지', 31)
            for row, text in enumerate(wrap_text(JOIN_NOTE, lambda text: self.text_width(text, 23), 600)):
                self.text(75, 370 - 42 * row, text, 23)
            self.text(75, 242, '동생 글씨야. 준비 주방 옆 보관실부터 가 보자.', 19)

    def draw_gallery_lock(self, scene):
        canvas.draw_rectangle(50, 68, 750, 524, 19, 22, 28, filled=True)
        canvas.draw_rectangle(50, 68, 750, 524, 165, 130, 92)
        self.text(75, 479, '사진 보관함', 32)
        self.text(75, 406, '촬영 장소 번호 한 자리', 21)
        self.text(75, 372, '인화 원본 번호 두 자리', 21)
        self.text(83, 285, '   '.join(scene.gallery_input.ljust(3, '_')), 38)
        self.text(75, 202, '숫자 입력   Backspace 지우기   Enter 확인', 16)
        if scene.message:
            self.text(75, 160, scene.message, 17)

    def draw_photo_print(self, x, y, width, height):
        canvas.draw_rectangle(x - 8, y - 22, x + width + 8, y + height + 8, 202, 187, 157, filled=True)
        image = self.image(ASSETS / 'art' / 'gallery_photo.png')
        image.draw(x + width // 2, y + height // 2, width, height)
        self.font(14).draw(x, y - 12, f'촬영 10.{VISIT_DAY:02d}', (68, 52, 40))

    def draw_gallery_photo_card(self):
        canvas.draw_rectangle(50, 68, 750, 524, 19, 22, 28, filled=True)
        canvas.draw_rectangle(50, 68, 750, 524, 165, 130, 92)
        self.text(75, 479, '갤러리 방문 사진', 32)
        self.draw_photo_print(90, 244, 288, 162)
        self.text(422, 387, '2층 조사 완료', 23)
        rows = wrap_text(GALLERY_PHOTO_NOTE, lambda text: self.text_width(text, 21), 287)
        for index, row in enumerate(rows):
            self.text(422, 338 - index * 29, row.rstrip(), 21)

    def draw_journal(self, scene):
        records = list(reversed(scene.puzzle.journal.items()))
        canvas.draw_rectangle(62, 165, 738, 408, 23, 27, 32, filled=True)
        canvas.draw_rectangle(62, 165, 738, 408, 136, 109, 74)
        if not records:
            self.text(84, 363, '아직 기록된 조사가 없습니다.', 24)
            self.text(84, 311, '별장에서 E로 조사한 내용을 여기에 모읍니다.', 20)
            return

        key, (room, title, message) = records[scene.journal_page]
        self.text(84, 368, f'{ROOM_LABELS[room]} · {title}', 25)
        self.text(84, 329, f'{scene.journal_page + 1} / {len(records)}', 17)
        if key == 'gallery_photo':
            self.draw_photo_print(507, 204, 192, 108)
        text_width = 390 if key == 'gallery_photo' else 630
        for index, row in enumerate(wrap_text(message, lambda text: self.text_width(text, 22), text_width)):
            self.text(84, 280 - index * 29, row.rstrip(), 22)
        self.text(62, 51, '왼쪽 / 오른쪽 이동    Esc 소지품    Tab 게임으로', 16)

    def sound(self, cue):
        if cue not in self.sounds:
            sound = (ASSETS / 'art' if cue in ('store_knock', 'rear_latch_bind', 'rear_latch_release') else OPENING_ART) / f'{cue}.wav'
            self.sounds[cue] = canvas.load_wav(str(sound))
        return self.sounds[cue]

    def play_sound(self, cue):
        if sdl.audio_on:
            self.sound(cue).play()

    def update_watcher_audio(self, puzzle, listening):
        if not sdl.audio_on:
            return
        player = puzzle.player
        distance = min((
            hypot(watcher.x - player.x, watcher.y - player.y)
            for watcher in puzzle.monsters
            if listening and watcher.kind == 'watcher' and watcher.room == puzzle.room and watcher.active
            and watcher.moving and not puzzle.observed(watcher)
        ), default=360)
        volume = round(72 * max(0.0, 1 - distance / 360))
        if volume:
            if self.watcher_channel < 0 or not sdl.Mix_Playing(self.watcher_channel):
                self.watcher_channel = sdl.Mix_PlayChannel(-1, self.sound('footsteps').wav, -1)
            if self.watcher_channel >= 0:
                sdl.Mix_Volume(self.watcher_channel, volume)
        elif self.watcher_channel >= 0:
            sdl.Mix_HaltChannel(self.watcher_channel)
            sdl.Mix_Volume(self.watcher_channel, 128)
            self.watcher_channel = -1

    def draw_opening(self, opening):
        for cue in opening.sounds:
            self.play_sound(cue)
        opening.sounds.clear()

        background = opening.background
        if background == 'corridor':
            thunder = opening.index == THUNDER_LINE and opening.cue_remaining > 0
            if thunder:
                progress = 1 - opening.cue_remaining / opening.cue_duration
                offset = round(7 * sin(tau * progress) * (1 - progress))
                viewport = sdl.SDL_Rect(offset, 0, WIDTH, HEIGHT)
                sdl.SDL_RenderSetViewport(sdl.renderer, byref(viewport))
            self.draw_hall()
            if opening.index is None or opening.index < DOOR_SLAM_LINE:
                canvas.draw_rectangle(402, 30, 470, 51, 49, 38, 28, filled=True)
                canvas.draw_line(402, 51, 430, 70, 151, 105, 66)
            else:
                self.draw_locked_entrance()
            if opening.blackout:
                self.lighting.draw(opening.puzzle)
            elif opening.dialogue is None:
                canvas.draw_rectangle(464, 249, 476, 261, 38, 42, 51, filled=True)
                canvas.draw_rectangle(466, 251, 474, 259, 139, 180, 189, filled=True)
                self.draw_sparkle(PHONE, opening.puzzle.player.animation_time)
            self.draw_actor(opening.puzzle.player, 'protagonist', 56)
            if thunder:
                sdl.SDL_RenderSetViewport(sdl.renderer, None)
                flash = round(235 * max(0, 1 - progress / 0.42))
                self.draw_fade(flash, (255, 255, 255))
        else:
            path = OPENING_ART / f'{background}.png'
            self.image(path).draw(400, 300, WIDTH, HEIGHT)
            if background == 'outside':
                self.draw_actor(opening.exterior, 'protagonist', 56)
                if opening.dialogue is None:
                    target = WINDOW if opening.stage == 'window' else DOORBELL
                    self.draw_sparkle(target, opening.exterior.animation_time)
        if opening.dialogue is None:
            self.text(22, 576, 'WASD 이동   E 조사', 16)
        elif not opening.cue_remaining:
            self.draw_dialogue(opening.dialogue)

    @staticmethod
    def draw_sparkle(point, elapsed):
        x, y = point
        for dx, dy, offset, scale in ((0, 13, 0.0, 1.0), (9, 21, 0.24, 0.55)):
            phase = (elapsed / 1.4 + offset) % 1
            pulse = (1 + cos(tau * phase)) * 0.5
            radius = max(2, round((5 + 6 * pulse) * scale))
            color = (255, round(188 + 52 * pulse), round(91 + 120 * pulse))
            cx, cy = x + dx, y + dy
            canvas.draw_rectangle(cx - 3, cy - 3, cx + 3, cy + 3, 83, 53, 28, filled=True)
            canvas.draw_line(cx - radius, cy, cx + radius, cy, *color)
            canvas.draw_line(cx, cy - radius, cx, cy + radius, *color)
            canvas.draw_rectangle(cx - 1, cy - 1, cx + 1, cy + 1, *color, filled=True)

    def draw_dialogue(self, dialogue):
        line = dialogue.line
        canvas.draw_rectangle(23, 15, 777, 166, 18, 21, 27, filled=True)
        canvas.draw_rectangle(23, 15, 777, 166, 165, 130, 92)
        canvas.draw_line(185, 126, 756, 126, 108, 85, 62)
        portrait = PORTRAITS.get(line.speaker, 'hero')
        self.image(OPENING_ART / f'{portrait}.png').draw(103, 127, 142, 142)
        canvas.draw_rectangle(30, 54, 176, 200, 165, 130, 92)
        self.text(185, 145, line.speaker, 19)

        size = 22
        if self.dialogue_layout is None or self.dialogue_layout[0] != line:
            def measure(text):
                return self.text_width(text, size)

            rows = wrap_text(line.text, measure, 565)
            while len(rows) > 3 and size > 10:
                size -= 1
                rows = wrap_text(line.text, measure, 565)
            self.dialogue_layout = (line, size, rows)

        _, size, rows = self.dialogue_layout
        remaining = int(dialogue.characters)
        for index, row in enumerate(rows):
            if remaining <= 0:
                break
            visible = row[:remaining].rstrip()
            if visible:
                self.text(185, 108 - index * (size + 5), visible, size)
            remaining -= len(row)
        if dialogue.complete:
            self.text(640, 31, '클릭 / Space', 15)

    @staticmethod
    def draw_fade(alpha, color=(0, 0, 0)):
        sdl.SDL_SetRenderDrawBlendMode(sdl.renderer, sdl.SDL_BLENDMODE_BLEND)
        canvas.draw_rectangle(0, 0, WIDTH, HEIGHT, *color, alpha, filled=True)
        sdl.SDL_SetRenderDrawBlendMode(sdl.renderer, sdl.SDL_BLENDMODE_NONE)

    def draw_hall(self):
        self.image(ASSETS / 'art' / 'hall.png').draw(400, 300, WIDTH, HEIGHT)
        for left, bottom, right, top in COMMON_WALLS:
            # Match the movement bounds and leave the entry gaps on the wood floor.
            canvas.draw_rectangle(left, bottom, right - 1, top - 1, 65, 58, 61, filled=True)
            canvas.draw_rectangle(left + 2, bottom + 4, right - 3, top - 5, 97, 83, 81, filled=True)
            canvas.draw_line(left + 2, top - 3, right - 3, top - 3, 156, 130, 106)
            canvas.draw_line(left + 2, bottom + 4, right - 3, bottom + 4, 37, 31, 37)
            canvas.draw_line(left + 2, bottom + 4, left + 2, top - 4, 126, 106, 95)

        left, bottom, right, top = HALL_DISPLAY
        canvas.draw_rectangle(left + 3, bottom + 4, right - 3, top - 4, 86, 63, 50, filled=True)
        for x in range(left + 11, right - 5, 13):
            canvas.draw_rectangle(x, bottom + 9, x + 4, top - 8, 158, 128, 78, filled=True)
        x, y = HALL_GUIDE
        canvas.draw_rectangle(x - 12, y - 4, x + 12, y + 7, 139, 107, 72, filled=True)
        canvas.draw_line(x - 7, y + 2, x + 7, y + 2, 224, 196, 143)

    def draw_hall_signs(self, player):
        color = (193, 158, 101)
        for x, y in ((212, 451), (250, 519)):
            canvas.draw_rectangle(x - 14, y - 9, x + 14, y + 9, 35, 30, 30, filled=True)
            canvas.draw_rectangle(x - 14, y - 9, x + 14, y + 9, 107, 84, 60)
            for stem in (x - 5, x + 5):
                canvas.draw_rectangle(stem - 3, y, stem + 3, y + 5, *color, filled=True)
                canvas.draw_line(stem, y, stem, y - 5, *color)
                canvas.draw_line(stem - 2, y - 5, stem + 2, y - 5, *color)
        for x, y in ((325, 452), (615, 472)):
            canvas.draw_rectangle(x - 14, y - 9, x + 14, y + 9, 35, 30, 30, filled=True)
            canvas.draw_rectangle(x - 14, y - 9, x + 14, y + 9, 107, 84, 60)
            canvas.draw_rectangle(x - 8, y - 3, x + 8, y + 3, *color)
            canvas.draw_line(x - 3, y + 5, x + 3, y + 5, *color)
        if hypot(player.x - 265, player.y - 455) <= 115:
            self.text(182, 430, '잔 표식', 14)
            self.text(307, 430, '쟁반 표식', 14)
            for tip, direction in ((162, 1), (382, -1)):
                canvas.draw_line(tip, 430, tip + direction * 14, 430, *color)
                canvas.draw_line(tip, 430, tip + direction * 5, 435, *color)
                canvas.draw_line(tip, 430, tip + direction * 5, 425, *color)

    @staticmethod
    def draw_locked_entrance():
        canvas.draw_rectangle(402, 30, 470, 51, 112, 75, 49, filled=True)
        canvas.draw_rectangle(454, 43, 460, 47, 237, 189, 108, filled=True)

    @staticmethod
    def draw_plate_and_door(pressed):
        left, bottom, right, top = PLATE
        _, door_y = DOOR_APPROACH
        canvas.draw_rectangle(right, door_y - 4, DOOR[0], door_y + 3, 64, 55, 48, filled=True)
        canvas.draw_line(right, door_y + 1, DOOR[0], door_y + 1, 152, 129, 97)
        canvas.draw_rectangle(left, bottom, right, top, 130, 105, 71)
        inset = 6 if pressed else 3
        color = (115, 133, 92) if pressed else (160, 136, 94)
        canvas.draw_rectangle(left + inset, bottom + inset, right - inset, top - inset, *color, filled=True)
        canvas.draw_line(left + inset, top - inset, right - inset, top - inset, 208, 186, 137)
        door_color = (97, 163, 112) if pressed else (151, 71, 57)
        canvas.draw_rectangle(*DOOR, *door_color, filled=True)
        approach_x, _ = DOOR_APPROACH
        canvas.draw_line(approach_x, door_y - 27, approach_x, door_y + 27, 148, 120, 83)

    @staticmethod
    def draw_wardrobe(opened):
        left, bottom, right, top = WARDROBE
        canvas.draw_rectangle(left, bottom, right, top, 75, 51, 39, filled=True)
        canvas.draw_rectangle(left + 3, bottom + 5, right - 6, top - 5,
                              *((36, 25, 26) if opened else (110, 77, 56)), filled=True)
        if not opened:
            # Put the visible front trim on the lit side of the cabinet's collision edge.
            canvas.draw_rectangle(left - 5, bottom + 2, left, top - 2, 132, 89, 57, filled=True)
            canvas.draw_line(left - 5, (bottom + top) // 2, right - 6, (bottom + top) // 2, 63, 40, 32)
            for y in (WARDROBE_HANDLE[1] - 9, WARDROBE_HANDLE[1] + 9):
                canvas.draw_rectangle(left - 9, y, left - 3, y + 3, 208, 173, 116, filled=True)

    @staticmethod
    def draw_investigation_props(puzzle):
        room = puzzle.room
        if room == 'hall':
            for x, y in ((440, 146), (451, 157), (460, 171)):
                canvas.draw_rectangle(x, y, x + 4, y + 8, 82, 74, 67, filled=True)
        elif room == 'dining':
            for x in (383, 402, 421):
                canvas.draw_rectangle(x, 269, x + 8, 277, 169, 157, 141, filled=True)
        elif room == 'kitchen':
            canvas.draw_rectangle(356, 264, 374, 274, 188, 172, 138, filled=True)
            canvas.draw_line(359, 270, 371, 270, 93, 77, 63)
            x, y = BATH_KEY_POINT
            canvas.draw_rectangle(x - 4, y - 4, x + 4, y + 5, 116, 106, 93)
            if BATH_KEY not in puzzle.items:
                canvas.draw_line(x, y + 3, x, y - 9, 212, 172, 102)
                canvas.draw_line(x, y - 9, x + 5, y - 9, 212, 172, 102)
        elif room == 'bath':
            canvas.draw_rectangle(496, 326, 526, 340, 119, 150, 154)
            canvas.draw_rectangle(499, 329, 523, 337, 67, 112, 122, filled=True)
            canvas.draw_rectangle(248, 395, 268, 405, 171, 164, 149, filled=True)
            canvas.draw_line(250, 398, 265, 402, 88, 126, 123)

    @staticmethod
    def draw_gallery_props(opened, photo_found):
        for (x, y), _, _, _ in GALLERY_INSPECTIONS:
            canvas.draw_rectangle(x - 13, y - 5, x + 13, y + 7, 176, 156, 118, filled=True)
            canvas.draw_line(x - 8, y + 2, x + 8, y + 2, 78, 61, 47)
        x, front_y = PHOTO_CASE
        y = front_y + 42
        canvas.draw_rectangle(x - 37, y - 18, x + 37, y + 18, 121, 86, 55, filled=True)
        if opened:
            canvas.draw_rectangle(x - 31, y - 13, x + 31, y + 13, 53, 39, 32, filled=True)
            if not photo_found:
                canvas.draw_rectangle(x - 17, y - 9, x + 17, y + 9, 205, 187, 157, filled=True)
                canvas.draw_rectangle(x - 14, y - 5, x + 14, y + 6, 96, 75, 56, filled=True)
        else:
            canvas.draw_rectangle(x - 17, y - 7, x + 17, y + 7, 61, 50, 43, filled=True)
            for offset in (-10, 0, 10):
                canvas.draw_line(x + offset, y - 3, x + offset, y + 3, 210, 178, 113)

    def draw_play(self, scene):
        puzzle = scene.puzzle
        if puzzle.room == 'hall':
            self.draw_hall()
            self.draw_locked_entrance()
            self.draw_plate_and_door(puzzle.door_open)
        else:
            self.image(ASSETS / 'art' / f'{puzzle.room}.png').draw(400, 300, WIDTH, HEIGHT)
        if puzzle.room == 'dining':
            self.draw_wardrobe(puzzle.wardrobe_open)
        if puzzle.in_guest_room:
            canvas.draw_rectangle(*EXIT, 97, 163, 112)
            if 'Guest register' not in puzzle.items:
                canvas.draw_rectangle(408, 328, 436, 344, 94, 73, 57, filled=True)
                canvas.draw_rectangle(410, 330, 434, 343, 222, 197, 146, filled=True)
                canvas.draw_line(422, 330, 422, 342, 109, 88, 62)

        for rectangle, destination, _, _ in PORTALS[puzzle.room]:
            locked = destination == 'bath' and not puzzle.bath_unlocked
            canvas.draw_rectangle(*rectangle, *((154, 79, 65) if locked else (151, 134, 96)))
            if locked:
                x, y = 623, 70
                canvas.draw_rectangle(x - 5, y - 4, x + 5, y + 4, 186, 146, 88, filled=True)
        self.draw_investigation_props(puzzle)
        if puzzle.room == 'upstairs':
            start, cover, short = PARTITION_WALLS
            for offset in (2, 24):
                canvas.draw_line(start[0] + offset, start[1], short[0] + offset, short[1], 122, 103, 77)
                canvas.draw_line(short[0] + offset, short[1], cover[0] + offset, cover[1], 122, 103, 77)
            for left, bottom, right, _ in (cover, short):
                canvas.draw_line(left, bottom, right, bottom, 168, 141, 101)
            left, bottom, right, top = PARTITION_WALLS[puzzle.partition]
            canvas.draw_rectangle(left, bottom, right, top, 80, 65, 56, filled=True)
            canvas.draw_rectangle(left + 2, bottom + 2, right - 2, top - 2, 158, 125, 90)
            self.draw_gallery_props(puzzle.gallery_case_open, GALLERY_PHOTO in puzzle.items)
            left, bottom, right, top = BATTERY_DESK
            canvas.draw_rectangle(*BATTERY_DESK, 79, 58, 47, filled=True)
            canvas.draw_rectangle(left + 2, top - 5, right - 1, top - 1, 137, 103, 71, filled=True)
            canvas.draw_line(left + 5, bottom + 5, left + 5, top - 8, 182, 149, 102)
            x, y = FLASHLIGHT_MOUNT
            canvas.draw_rectangle(x - 14, y - 9, x + 14, y + 9, 119, 94, 66, filled=True)
            if not puzzle.has_flashlight:
                canvas.draw_rectangle(x - 9, y - 3, x + 7, y + 3, 67, 76, 74, filled=True)
                canvas.draw_rectangle(x + 5, y - 5, x + 10, y + 5, 198, 177, 120, filled=True)

        hidden = []
        lit_shades = []
        for monster in sorted(puzzle.monsters, key=lambda actor: -actor.y):
            if not monster.active or monster.room != puzzle.room:
                continue
            if puzzle.light_at(monster.x, monster.y):
                shade_lit = puzzle.shade_lit(monster)
                self.draw_actor(monster, monster.kind, 56 if shade_lit else 64)
                if shade_lit:
                    lit_shades.append(monster)
            else:
                hidden.append(monster)

        self.lighting.draw(puzzle)
        for shade in lit_shades:
            x, y = round(shade.x), round(shade.y)
            canvas.draw_line(x - 7, y - 4, x + 7, y - 4, 153, 129, 192)
        for monster in hidden:
            x, y = round(monster.x), round(monster.y) + 28
            if monster.kind == 'shade':
                canvas.draw_line(x, y - 2, x, y + 2, 177, 157, 204)
            else:
                canvas.draw_rectangle(x - 4, y, x - 3, y + 1, 208, 191, 150, filled=True)
                canvas.draw_rectangle(x + 3, y, x + 4, y + 1, 208, 191, 150, filled=True)
        self.draw_actor(puzzle.player, 'protagonist', 56)

        canvas.draw_rectangle(0, 552, WIDTH, HEIGHT, 17, 19, 23, filled=True)
        self.text(19, 579, ROOM_LABELS[puzzle.room], 20)
        if puzzle.has_flashlight:
            self.draw_battery_hud(puzzle)
        if scene.show_hints:
            flashlight_hint = '   F 손전등' if puzzle.has_flashlight else ''
            self.text(19, 560, f'WASD 이동   Space+WASD 방향 전환   E 조사{flashlight_hint}   Tab 소지품·기록   Esc 메뉴', 14)
        battery_hold = getattr(scene, 'battery_hold', None)
        if battery_hold is not None:
            self.text(566, 560, 'G 교체', 13)
            canvas.draw_rectangle(620, 557, 769, 564, 139, 111, 74)
            end = 622 + int(145 * battery_hold / BATTERY_SWAP_HOLD)
            canvas.draw_rectangle(622, 559, end, 562, 215, 167, 93, filled=True)
        elif scene.show_hints and puzzle.can_replace_battery:
            label = 'G 교체' if puzzle.battery_seconds == 0 else 'G 길게 교체'
            self.text(691, 560, label, 13)
        if scene.screen == 'play' and scene.message:
            canvas.draw_rectangle(0, 0, WIDTH, 32, 17, 19, 23, filled=True)
            self.text(19, 16, scene.message, 16)
        for rect, _, _, label in PORTALS[puzzle.room]:
            if abs(puzzle.player.x - (rect[0] + rect[2]) / 2) < 75 and abs(puzzle.player.y - (rect[1] + rect[3]) / 2) < 75:
                if rect == BATH_DOOR and not puzzle.bath_unlocked:
                    label = '공용 욕실 (잠김)'
                self.text(rect[0], min(rect[1] - 10, 537), label, 14)
        if puzzle.at_partition:
            x, y = PARTITION_CONTROL
            self.draw_sparkle(PARTITION_CONTROL, puzzle.player.animation_time)
            current = f'현재 · {PARTITION_LABELS[puzzle.partition]}'
            following = f'E 다음 위치 · {PARTITION_LABELS[puzzle.next_partition]}'
            panel_width = max(self.text_width(current, 14), self.text_width(following, 14)) + 18
            canvas.draw_rectangle(x - 157, y - 52, x - 157 + panel_width, y - 9, 20, 22, 27, filled=True)
            self.text(x - 148, y - 20, current, 14)
            self.text(x - 148, y - 39, following, 14)
        if puzzle.at_flashlight_mount and not puzzle.has_flashlight:
            self.draw_sparkle(FLASHLIGHT_MOUNT, puzzle.player.animation_time)
            self.text(77, 176, 'E 비상 손전등', 15)
        for point, key, _, _ in INSPECTIONS.get(puzzle.room, ()):
            distance = hypot(puzzle.player.x - point[0], puzzle.player.y - point[1])
            if distance <= 95 and puzzle.light_at(*point):
                self.draw_sparkle(point, puzzle.player.animation_time)
            if key == PRINT_LIST_KEY and distance <= 43:
                prompt = 'E 인화 목록' if puzzle.light_at(*point) == 2 else '목록을 바라보고 E'
                self.text(point[0] - 79, point[1] - 66, prompt, 15)
        if puzzle.room == 'upstairs' and hypot(
            puzzle.player.x - PHOTO_CASE[0], puzzle.player.y - PHOTO_CASE[1],
        ) <= PHOTO_CASE_RADIUS + 40:
            self.draw_sparkle(PHOTO_CASE, puzzle.player.animation_time)
            if puzzle.at_gallery_case:
                self.text(510, 94, 'E 사진 보관함', 15)
        if puzzle.room == 'upstairs':
            drawer_distance = hypot(puzzle.player.x - BATTERY_DRAWER[0], puzzle.player.y - BATTERY_DRAWER[1])
            if not puzzle.spare_taken and drawer_distance <= 88:
                self.draw_sparkle(BATTERY_DRAWER, puzzle.player.animation_time)
            if puzzle.at_battery_desk:
                self.text(447, 207, 'E 안내 데스크', 15)
        if puzzle.in_guest_room and 'Guest register' not in puzzle.items:
            self.draw_sparkle((422, 336), puzzle.player.animation_time)
        if puzzle.room == 'dining' and not puzzle.wardrobe_open:
            self.draw_sparkle(WARDROBE_HANDLE, puzzle.player.animation_time)
        if puzzle.in_rear_exit:
            self.draw_rear_kitchen(puzzle)
        if puzzle.room == 'kitchen':
            x, y = STORE_POINT
            canvas.draw_rectangle(x - 16, y + 1, x + 15, y + 13, 107, 82, 60, filled=True)
            canvas.draw_rectangle(x + 3, y + 4, x + 8, y + 8, 172, 144, 100, filled=True)
            if puzzle.at_store and puzzle.has_join_note and not puzzle.reunited:
                self.text(598, y - 11, 'E 세 번 두드리기', 15)
        if puzzle.room == 'hall':
            self.draw_hall_signs(puzzle.player)
            self.draw_sparkle((536, 330), puzzle.player.animation_time)
            self.draw_sparkle((736, 330), puzzle.player.animation_time + 0.32)

    def draw_rear_kitchen(self, puzzle):
        rear = puzzle.rear
        left, bottom, right, _ = REAR_GATE
        if rear.sibling_outside:
            for post in (left, right):
                canvas.draw_rectangle(post - 2, bottom - 5, post + 2, bottom + 2, 174, 164, 117, filled=True)
            canvas.draw_line(left, bottom - 5, right, bottom - 5, 174, 164, 117)
            center = (left + right) // 2
            canvas.draw_line(center - 7, bottom - 14, center, bottom - 7, 221, 187, 126)
            canvas.draw_line(center, bottom - 7, center + 7, bottom - 14, 221, 187, 126)
        else:
            canvas.draw_rectangle(left, bottom - 5, right, bottom + 2, 152, 108, 86, filled=True)
        self.text(618, 527, '열린 후문' if rear.sibling_outside else '후문', 15)

        x, y = LATCH_POINT
        if not rear.latch.learned:
            self.text(x - 82, y + 16, '걸쇠 시험 장치', 14)
        panel_y = y - 4 * rear.latch.pressure
        canvas.draw_rectangle(x - 19, y - 12, x + 13, y + 13, 37, 33, 32, filled=True)
        canvas.draw_rectangle(x - 19, y - 12, x + 13, y + 13, 114, 92, 67)
        canvas.draw_rectangle(x - 16, y - 5, x - 10, y + 4, 136, 115, 88)
        canvas.draw_rectangle(x - 5, panel_y - 5, x + 9, panel_y + 4, 181, 147, 97, filled=True)
        tip_x = x - 7 if rear.latch.moved else x - 15
        bolt_y = panel_y + (7 if rear.latch.moved else 0)
        canvas.draw_rectangle(tip_x, bolt_y - 1, x + 4, bolt_y + 1, 223, 200, 146, filled=True)
        canvas.draw_line(x - 13, y - 9, x - 9, y - 6, 163, 114, 83)

        if not rear.sibling_outside:
            start_x, start_y = SIBLING_START
            end_x, end_y = SIBLING_THRESHOLD
            x = round(start_x + (end_x - start_x) * rear.crossing)
            y = round(start_y + (end_y - start_y) * rear.crossing)
            moving = rear.crossing > 0
            facing = (0, -1) if rear.retreating else (0, 1)
            sibling = Actor(x, y, 9, facing, moving, rear.crossing)
            self.draw_actor(sibling, 'protagonist', 44, tint=(144, 201, 223))
            self.text(x - 16, y - 13, '동생', 13)

        if rear.sibling_outside:
            hint = '동생: 이쪽이야!'
        elif rear.retreating:
            hint = '시야가 끊겼다. 동생이 물러난다.'
        elif rear.crossing:
            hint = '동생이 걸쇠를 열고 있다. 계속 바라보자.'
        elif rear.latch.learned:
            hint = 'Watcher를 후문에서 떼어 놓고 바라보자.'
        elif puzzle.at_rear_latch:
            hint = 'Q 밀기 / X 당기기 · 누른 채 E로 걸쇠 시험'
        else:
            hint = '보관실 옆 걸쇠 시험 장치를 살펴보자.'
        canvas.draw_rectangle(16, 40, 39 + self.text_width(hint, 16), 70, 20, 22, 27, filled=True)
        self.text(27, 55, hint, 16)

    def draw_battery_hud(self, puzzle):
        charge = puzzle.battery_seconds
        self.image(ASSETS / 'art' / 'battery_hud.png').draw(600, 579, 42, 42)
        canvas.draw_rectangle(620, 573, 674, 585, 146, 120, 81)
        if charge > 0:
            color = (210, 143, 78) if charge <= BATTERY_LOW else (178, 165, 114)
            width = ceil(50 * charge / BATTERY_CAPACITY)
            canvas.draw_rectangle(622, 575, 621 + width, 583, *color, filled=True)
        percentage = ceil(100 * charge / BATTERY_CAPACITY)
        if charge == 0:
            status = '방전'
        elif charge <= BATTERY_LOW:
            status = f'잔량 부족 {percentage}%'
        else:
            state = '켜짐' if puzzle.flashlight else '꺼짐'
            status = f'{state} {percentage}%'
        self.text(683, 579, status, 15)

    def draw_actor(self, actor, name, size, tint=None):
        dx, dy = actor.facing
        row = (2 if dx > 0 else 1) if abs(dx) > abs(dy) else (3 if dy > 0 else 0)
        suffix = '-v1.png' if actor.moving else '-idle-v1.png'
        columns = (1, 2, 3, 2) if actor.moving else (0, 1, 2, 3)
        column = columns[int(actor.animation_time * (8 if actor.moving else 3)) % 4]
        image = self.image(ASSETS.parent / 'assets' / 'sprites' / (name + suffix))
        left, right = round(column * image.w / 4), round((column + 1) * image.w / 4)
        top, bottom = round(row * image.h / 4), round((row + 1) * image.h / 4)
        if tint is not None:
            sdl.SDL_SetTextureColorMod(image.texture, *tint)
        try:
            image.clip_draw(left, image.h - bottom, right - left, bottom - top,
                            round(actor.x), round(actor.y + size * 0.40), size, size)
        finally:
            if tint is not None:
                sdl.SDL_SetTextureColorMod(image.texture, 255, 255, 255)

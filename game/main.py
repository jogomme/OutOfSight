from pathlib import Path
import sys

import pico2d as canvas

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from game.dialogue import Dialogue, Line
from game.ending import RESCUE_LINES, REUNION_KEY, REUNION_LINES, YARD_WALK_TIME
from game.first_puzzle import FIRST_ENCOUNTER, HEIGHT, WIDTH, FirstPuzzle, contains
from game.framework import run
from game.gallery import BATTERY_SWAP_HOLD, SPARE_BATTERY
from game.opening import Opening, PHONE_ITEM, WINDOW
from game.persistence import load_game, save_game
from game.view import GameView, SKIP_BUTTON


FADE_TIME = 0.22
BLACK_HOLD = 0.12
AUTOSAVE_INTERVAL = 60.0
GALLERY_DIGITS = {
    key: str(digit)
    for digit in range(10)
    for key in (getattr(canvas, f'SDLK_{digit}'), getattr(canvas, f'SDLK_KP_{digit}'))
}


class LodgeScene:
    def __init__(self, save_path):
        self.slot_paths = (
            save_path,
            save_path.with_stem(f'{save_path.stem}_2'),
            save_path.with_stem(f'{save_path.stem}_3'),
        )
        self.active_slot = None
        self.pending_slot = None
        self.retry_parent = None
        self.slot_mode = 'new'
        self.autosave_elapsed = 0.0
        self.puzzle = FirstPuzzle()
        self.screen = 'title'
        self.settings_parent = 'title'
        self.show_hints = True
        self.message = ''
        self.view = GameView()
        self.opening = None
        self.skip_update = False
        self.thought = None
        self.after_thought = None
        self.journal_page = 0
        self.gallery_input = ''
        self.fade_elapsed = None
        self.fade_action = None
        self.battery_hold = None
        self.latch_test_requested = False
        self.yard_elapsed = 0.0
        self.completion_unsaved = False

    def set_screen(self, screen):
        self.latch_test_requested = False
        self.puzzle.hold_rear_panel(False, False)
        self.battery_hold = None
        self.screen = screen
        self.message = ''
        self.thought = None
        self.after_thought = None

    def start(self):
        self.autosave_elapsed = 0.0
        self.puzzle = FirstPuzzle()
        self.opening = Opening(self.puzzle)
        self.set_screen('opening')

    @property
    def save_path(self):
        return self.slot_paths[self.active_slot] if self.active_slot is not None else None

    def choose_slots(self, mode):
        self.slot_mode = mode
        self.set_screen('slots')

    def select_slot(self, index):
        if self.slot_mode == 'new':
            if self.slot_paths[index].is_file():
                self.pending_slot = index
                self.set_screen('confirm_slot')
                self.message = '이 슬롯은 다음 저장 시 새 진행으로 덮어씁니다.'
            else:
                self.start_in_slot(index)
        else:
            self.load_slot(index)

    def start_in_slot(self, index):
        self.active_slot = index
        self.start()

    def transition(self, action):
        self.battery_hold = None
        self.fade_elapsed = 0.0
        self.fade_action = action

    @property
    def fade_alpha(self):
        elapsed = self.fade_elapsed
        if elapsed is None:
            return 0
        if elapsed < FADE_TIME:
            return round(255 * elapsed / FADE_TIME)
        return round(255 * max(0.0, min(1.0, (2 * FADE_TIME + BLACK_HOLD - elapsed) / FADE_TIME)))

    def finish_opening(self):
        self.puzzle.player.x, self.puzzle.player.y = FIRST_ENCOUNTER
        self.puzzle.player.facing = (1, 0)
        if PHONE_ITEM in self.puzzle.items:
            self.puzzle.record_inspection('phone', '동생의 휴대전화', '별장 복도 바닥에서 동생의 휴대전화를 주웠다.')
        self.opening = None
        self.set_screen('play')
        self.skip_update = True

    def skip_opening(self):
        opening = self.opening
        while opening.dialogue and not opening.cue_remaining:
            dialogue = opening.dialogue
            dialogue.characters = len(dialogue.line.text)
            if opening.changes_place or dialogue.index == len(dialogue.lines) - 1:
                self.advance_dialogue()
                return
            self.advance_opening()

    def advance_dialogue(self):
        if self.thought:
            previous = self.thought.index
            if self.thought.advance():
                self.thought = None
                after = self.after_thought
                self.after_thought = None
                self.skip_update = True
                if after is not None:
                    after()
            elif self.thought.index != previous and self.thought.line.speaker == '전화 연결음':
                self.view.play_sound('ring')
            return
        if self.screen != 'opening' or self.opening.dialogue is None:
            return
        if self.opening.dialogue.complete and self.opening.changes_place:
            self.transition(self.advance_opening)
        else:
            self.advance_opening()

    def advance_opening(self):
        if self.opening.advance():
            self.finish_opening()

    def show_thought(self, message):
        self.battery_hold = None
        self.thought = Dialogue([Line(self.screen, '주인공 · 생각', '생각', message)])

    def knock_on_store(self):
        self.set_screen('knocking')
        self.knocks = 1
        self.knock_elapsed = 0.0
        self.view.play_sound('store_knock')

    def update_knocks(self, dt):
        self.knock_elapsed += dt
        if self.knock_elapsed < 0.3:
            return
        self.knock_elapsed -= 0.3
        if self.knocks < 3:
            self.knocks += 1
            self.view.play_sound('store_knock')
        else:
            self.view.play_sound('lock')
            self.set_screen('play')
            self.thought = Dialogue(REUNION_LINES)
            self.after_thought = self.finish_reunion

    def finish_reunion(self):
        self.puzzle.record_inspection(REUNION_KEY, '보관실에서 재회', '동생을 찾았다. 주방 후문으로 함께 나가기로 했다.')

    def attempt_rear_latch(self):
        released = self.puzzle.test_rear_latch()
        self.view.play_sound('rear_latch_release' if released else 'rear_latch_bind')
        self.message = ('동생: 문을 누르니까 걸쇠가 움직여. 내가 열게.' if released
                        else '쇠가 받이쇠에 긁힌다. 걸쇠가 움직이지 않는다.')

    def retry_rear_exit(self):
        if self.puzzle.retry_rear_exit():
            self.set_screen('play')
            self.skip_update = True

    def show_ending_yard(self):
        self.yard_elapsed = 0.0
        self.set_screen('ending_yard')

    def call_rescue(self):
        self.thought = Dialogue(RESCUE_LINES)
        self.after_thought = lambda: self.transition(self.complete_ending)

    def complete_ending(self):
        if self.puzzle.rear.completed:
            return
        self.puzzle.rear.completed = True
        self.set_screen('completed')
        self.save_ending_completion()

    def save_ending_completion(self):
        self.completion_unsaved = not self.write_save(automatic=False)
        if self.completion_unsaved:
            self.message = '완료 상태를 저장하지 못했습니다.'

    def inspect_opening(self):
        if self.opening.stage == 'window' and self.opening.near(self.opening.exterior, WINDOW):
            self.transition(self.opening.interact)
        else:
            message = self.opening.interact()
            if message:
                self.show_thought(message)

    @property
    def can_retry_gallery(self):
        return self.puzzle.room == 'upstairs' and self.puzzle.has_flashlight

    def confirm_gallery_retry(self):
        if self.can_retry_gallery:
            self.retry_parent = self.screen
            self.set_screen('confirm_gallery_retry')

    def retry_gallery(self):
        if self.puzzle.retry_gallery():
            self.autosave_elapsed = 0.0
            self.gallery_input = ''
            self.journal_page = 0
            self.set_screen('play')
            self.skip_update = True

    def battery_swap_hint(self):
        if not self.puzzle.has_flashlight:
            return '교체하려면 먼저 손전등을 찾아야 해.'
        if SPARE_BATTERY not in self.puzzle.items:
            return '예비 건전지가 없어.'
        return '손전등에 새 건전지가 들어 있어.'

    def confirm_battery_swap(self):
        if self.puzzle.can_replace_battery:
            self.set_screen('confirm_battery_swap')
        else:
            self.message = self.battery_swap_hint()

    def begin_battery_swap(self):
        if self.battery_hold is not None:
            return
        if not self.puzzle.can_replace_battery:
            self.message = self.battery_swap_hint()
        elif self.puzzle.battery_seconds == 0:
            self.replace_battery()
        else:
            self.battery_hold = 0.0
            self.message = ''

    def update_battery_swap(self, dt, held):
        if not held:
            self.battery_hold = None
        elif self.battery_hold is not None:
            self.battery_hold += dt
            if self.battery_hold >= BATTERY_SWAP_HOLD:
                self.replace_battery()

    def replace_battery(self):
        self.battery_hold = None
        if self.puzzle.replace_battery():
            if self.screen == 'confirm_battery_swap':
                self.set_screen('inventory')
            self.view.play_sound('lock')
            self.message = '예비 건전지로 교체했다.'

    def restart_puzzle(self):
        self.autosave_elapsed = 0.0
        has_phone = PHONE_ITEM in self.puzzle.items
        self.puzzle = FirstPuzzle()
        if has_phone:
            self.puzzle.items.append(PHONE_ITEM)
            self.finish_opening()
        else:
            self.opening = None
            self.set_screen('play')

    def save(self, automatic=False):
        if self.save_path is None or self.screen not in ('play', 'pause') or self.puzzle.caught:
            return
        if self.puzzle.in_rear_exit and self.puzzle.rear.latch.learned:
            if not automatic and self.screen == 'pause':
                self.set_screen('confirm_rear_save')
            return
        self.write_save(automatic)

    def save_rear_checkpoint(self):
        self.set_screen('pause')
        self.write_save(automatic=False)

    def write_save(self, automatic):
        path = self.save_path
        if path is None:
            return False
        self.autosave_elapsed = 0.0
        try:
            save_game(path, self.puzzle, self.show_hints)
        except OSError:
            self.message = '저장하지 못했습니다. 저장 폴더의 쓰기 권한을 확인해 주세요.'
            return False
        self.message = '자동 저장했습니다.' if automatic else '진행 상황을 저장했습니다.'
        return True

    def load(self):
        if self.active_slot is not None:
            self.load_slot(self.active_slot)

    def load_slot(self, index):
        try:
            puzzle, hints = load_game(self.slot_paths[index])
        except FileNotFoundError:
            self.message = '저장된 게임이 없습니다.'
        except (OSError, ValueError, TypeError, KeyError, OverflowError):
            self.message = '저장된 게임을 읽을 수 없습니다.'
        else:
            self.active_slot = index
            self.autosave_elapsed = 0.0
            self.puzzle = puzzle
            self.show_hints = hints
            self.completion_unsaved = False
            self.set_screen('completed' if puzzle.rear.completed else 'play')
            self.message = '저장한 게임을 불러왔습니다.'

    def settings(self):
        self.settings_parent = self.screen
        self.set_screen('settings')

    def toggle_hints(self):
        self.show_hints = not self.show_hints

    def open_journal(self):
        self.journal_page = 0
        self.set_screen('journal')

    def turn_journal_page(self, step):
        last_page = max(0, len(self.puzzle.journal) - 1)
        self.journal_page = max(0, min(self.journal_page + step, last_page))

    def inspect_gallery_case(self):
        if self.puzzle.gallery_case_open:
            self.set_screen('gallery_case')
        else:
            self.puzzle.interact()
            self.gallery_input = ''
            self.set_screen('gallery_lock')

    def inspect_gallery_photo(self):
        self.puzzle.interact()
        self.set_screen('gallery_photo')

    def inspect_join_note(self):
        self.puzzle.read_join_note()
        self.set_screen('gallery_note')

    def add_gallery_digit(self, digit):
        if len(self.gallery_input) < 3:
            self.gallery_input += digit
            self.message = ''

    def delete_gallery_digit(self):
        self.gallery_input = self.gallery_input[:-1]
        self.message = ''

    def submit_gallery_code(self):
        if self.puzzle.unlock_gallery_case(self.gallery_input):
            self.view.play_sound('lock')
            self.set_screen('play')
            self.message = '보관함이 열렸다. E로 안을 확인해 보자.'
        elif len(self.gallery_input) == 3:
            self.message = '번호가 맞지 않아. 표찰과 인화 목록을 다시 보자.'
        else:
            self.message = '번호 세 자리를 입력해야 해.'

    def back(self):
        if self.screen == 'slots':
            self.set_screen('title')
        elif self.screen == 'confirm_slot':
            self.set_screen('slots')
        elif self.screen == 'confirm_gallery_retry':
            self.set_screen(self.retry_parent)
        elif self.screen == 'confirm_rear_save':
            self.set_screen('pause')
        elif self.screen == 'settings':
            self.set_screen(self.settings_parent)
        elif self.screen in ('journal', 'confirm_battery_swap'):
            self.set_screen('inventory')
        elif self.screen in ('gallery_photo', 'gallery_note'):
            self.set_screen('gallery_case')
        elif self.screen in ('pause', 'inventory', 'gallery_lock', 'gallery_case'):
            self.set_screen('play')
        elif self.screen == 'play':
            self.set_screen('pause')

    def buttons(self):
        if self.screen == 'title':
            actions = [('새 게임', lambda: self.choose_slots('new')),
                       ('이어하기', lambda: self.choose_slots('load')), ('설정', self.settings)]
        elif self.screen == 'slots':
            actions = [
                (f"{index + 1}번 슬롯 · {'저장 있음' if path.is_file() else '비어 있음'}",
                 lambda index=index: self.select_slot(index))
                for index, path in enumerate(self.slot_paths)
            ]
            actions.append(('뒤로', self.back))
        elif self.screen == 'confirm_slot':
            actions = [('이 슬롯으로 시작', lambda: self.start_in_slot(self.pending_slot)), ('뒤로', self.back)]
        elif self.screen == 'confirm_gallery_retry':
            actions = [('2층 다시 시작', self.retry_gallery), ('취소', self.back)]
        elif self.screen == 'confirm_battery_swap':
            actions = [('예비 건전지로 교체', self.replace_battery), ('취소', self.back)]
        elif self.screen == 'confirm_rear_save':
            actions = [('이 지점으로 저장', self.save_rear_checkpoint), ('취소', self.back)]
        elif self.screen == 'completed':
            actions = [('타이틀로 돌아가기', lambda: self.set_screen('title'))]
            if self.completion_unsaved and self.save_path is not None:
                actions.append(('완료 기록 다시 저장', self.save_ending_completion))
        elif self.screen == 'game_over':
            actions = []
            if self.save_path and self.save_path.is_file():
                actions.append(('이어하기', self.load))
            if self.puzzle.in_rear_exit:
                actions.append(('후문부터 다시 시도', self.retry_rear_exit))
            if self.can_retry_gallery:
                actions.append(('2층부터 다시 시도', self.confirm_gallery_retry))
            actions.extend([
                ('첫 퍼즐 다시 시도', self.restart_puzzle),
                ('타이틀로 돌아가기', lambda: self.set_screen('title')),
            ])
        elif self.screen == 'pause':
            if self.puzzle.in_rear_exit:
                retry = ('후문부터 다시 시도', self.retry_rear_exit)
            elif self.can_retry_gallery:
                retry = ('2층부터 다시 시도', self.confirm_gallery_retry)
            else:
                retry = ('퍼즐 다시 시작', self.restart_puzzle)
            actions = [
                ('게임으로 돌아가기', self.back), ('저장하기', self.save), ('불러오기', self.load),
                ('설정', self.settings), retry,
                ('타이틀로 돌아가기', lambda: self.set_screen('title')),
            ]
        elif self.screen == 'settings':
            state = '켜짐' if self.show_hints else '꺼짐'
            actions = [(f'조작 안내 · {state}', self.toggle_hints), ('뒤로', self.back)]
        elif self.screen == 'inventory':
            controls = [((62, 116, 311, 155), '조사 기록  [J]', self.open_journal),
                        ((62, 70, 311, 109), '뒤로', self.back)]
            if SPARE_BATTERY in self.puzzle.items:
                controls.append(((453, 116, 738, 155), '예비 건전지로 교체', self.confirm_battery_swap))
            return controls
        elif self.screen == 'journal':
            controls = [((62, 84, 232, 128), '소지품으로', self.back)]
            if self.journal_page > 0:
                controls.append(((430, 84, 574, 128), '이전 기록', lambda: self.turn_journal_page(-1)))
            if self.journal_page + 1 < len(self.puzzle.journal):
                controls.append(((594, 84, 738, 128), '다음 기록', lambda: self.turn_journal_page(1)))
            return controls
        elif self.screen == 'gallery_lock':
            controls = [
                ((62, 86, 215, 130), '닫기 [Esc]', self.back),
                ((230, 86, 401, 130), '소지품 [Tab]', lambda: self.set_screen('inventory')),
            ]
            keys = [(str(digit), lambda digit=digit: self.add_gallery_digit(str(digit)))
                    for digit in range(1, 10)]
            keys.extend([('지우기', self.delete_gallery_digit),
                         ('0', lambda: self.add_gallery_digit('0')),
                         ('확인', self.submit_gallery_code)])
            for index, (label, action) in enumerate(keys):
                row, column = divmod(index, 3)
                x, y = 435 + column * 90, 353 - row * 54
                controls.append(((x, y, x + 82, y + 46), label, action))
            return controls
        elif self.screen == 'gallery_case':
            return [((75, 302, 353, 360), '10월 18일 사진 [1]', self.inspect_gallery_photo),
                    ((439, 302, 717, 360), '10월 19일 쪽지 [2]', self.inspect_join_note),
                    ((75, 92, 246, 136), '닫기 [Esc]', self.back)]
        elif self.screen in ('gallery_photo', 'gallery_note'):
            return [((75, 86, 285, 130), '보관함으로 [Esc]', self.back)]
        else:
            return []
        if self.screen == 'game_over':
            return [((275, 216 - index * 46, 525, 255 - index * 46), label, action)
                    for index, (label, action) in enumerate(actions)]
        return [
            ((62, 297 - index * 46, 311, 336 - index * 46), label, action)
            for index, (label, action) in enumerate(actions)
        ]

    def handle_event(self, event):
        if event.type == canvas.SDL_KEYUP and event.key == canvas.SDLK_g:
            self.battery_hold = None
        if self.fade_elapsed is not None or self.screen == 'knocking':
            return
        if event.type == canvas.SDL_MOUSEBUTTONDOWN and event.button == canvas.SDL_BUTTON_LEFT:
            x, y = event.x, HEIGHT - 1 - event.y
            if self.screen == 'opening' and contains(SKIP_BUTTON, x, y):
                self.skip_opening()
            elif self.thought or self.screen == 'opening':
                self.advance_dialogue()
            else:
                for rect, _, action in self.buttons():
                    if contains(rect, x, y):
                        action()
                        break
            return
        if event.type != canvas.SDL_KEYDOWN or getattr(event, 'repeat', False):
            return
        if self.thought or self.screen == 'opening':
            if event.key == canvas.SDLK_SPACE:
                self.advance_dialogue()
            elif event.key == canvas.SDLK_e and self.thought is None and self.opening.dialogue is None:
                self.inspect_opening()
            return
        if self.screen == 'gallery_lock':
            if event.key in GALLERY_DIGITS:
                self.add_gallery_digit(GALLERY_DIGITS[event.key])
            elif event.key == canvas.SDLK_BACKSPACE:
                self.delete_gallery_digit()
            elif event.key in (canvas.SDLK_RETURN, canvas.SDLK_KP_ENTER):
                self.submit_gallery_code()
            elif event.key == canvas.SDLK_TAB:
                self.set_screen('inventory')
            elif event.key == canvas.SDLK_ESCAPE:
                self.back()
            return
        if self.screen == 'ending_yard':
            if event.key in (canvas.SDLK_e, canvas.SDLK_RETURN) and self.yard_elapsed >= YARD_WALK_TIME:
                self.call_rescue()
            return
        if self.screen == 'gallery_case' and event.key in GALLERY_DIGITS:
            digit = GALLERY_DIGITS[event.key]
            if digit == '1':
                self.inspect_gallery_photo()
            elif digit == '2':
                self.inspect_join_note()
            return
        if self.screen in ('gallery_photo', 'gallery_note') and event.key in (
            canvas.SDLK_RETURN, canvas.SDLK_SPACE, canvas.SDLK_e, canvas.SDLK_TAB,
        ):
            self.back()
        elif event.key == canvas.SDLK_ESCAPE:
            self.back()
        elif self.screen == 'title' and event.key == canvas.SDLK_RETURN:
            self.choose_slots('new')
        elif event.key == canvas.SDLK_TAB and self.screen in ('play', 'inventory', 'journal'):
            self.set_screen('inventory' if self.screen == 'play' else 'play')
        elif self.screen == 'inventory' and event.key == canvas.SDLK_j:
            self.open_journal()
        elif self.screen == 'journal':
            if event.key == canvas.SDLK_LEFT:
                self.turn_journal_page(-1)
            elif event.key == canvas.SDLK_RIGHT:
                self.turn_journal_page(1)
        elif self.screen == 'play':
            if event.key == canvas.SDLK_f:
                self.puzzle.toggle_flashlight()
                if self.puzzle.has_flashlight and self.puzzle.battery_seconds == 0:
                    self.message = '손전등이 방전됐다.'
            elif event.key == canvas.SDLK_g:
                self.begin_battery_swap()
            elif event.key == canvas.SDLK_e:
                if self.puzzle.at_store and self.puzzle.has_join_note and not self.puzzle.reunited:
                    self.knock_on_store()
                elif self.puzzle.at_rear_latch and not self.puzzle.rear.latch.learned:
                    self.latch_test_requested = True
                elif self.puzzle.at_partition:
                    self.message = self.puzzle.move_partition()
                elif self.puzzle.at_gallery_case:
                    self.inspect_gallery_case()
                else:
                    self.show_thought(self.puzzle.interact())
            elif event.key == canvas.SDLK_r:
                if self.puzzle.in_rear_exit:
                    self.retry_rear_exit()
                elif self.can_retry_gallery:
                    self.confirm_gallery_retry()
                else:
                    self.restart_puzzle()

    def update(self, dt):
        if self.fade_elapsed is not None:
            self.fade_elapsed += dt
            if self.fade_elapsed >= FADE_TIME and self.fade_action is not None:
                action = self.fade_action
                self.fade_action = None
                action()
            if self.fade_elapsed >= 2 * FADE_TIME + BLACK_HOLD:
                self.fade_elapsed = None
            return
        if self.screen == 'knocking':
            self.update_knocks(dt)
            return
        if self.thought:
            self.thought.update(dt)
            return
        if self.skip_update:
            self.skip_update = False
            return
        if self.screen == 'opening' and self.opening.dialogue:
            self.opening.update(dt)
            return
        if self.screen == 'ending_yard':
            self.yard_elapsed = min(YARD_WALK_TIME, self.yard_elapsed + dt)
            return
        if self.screen not in ('play', 'opening') or not canvas.SDL_GetKeyboardFocus():
            self.battery_hold = None
            self.latch_test_requested = False
            self.puzzle.hold_rear_panel(False, False)
            return
        keys = canvas.SDL_GetKeyboardState(None)
        horizontal = keys[canvas.SDL_SCANCODE_D] - keys[canvas.SDL_SCANCODE_A]
        vertical = keys[canvas.SDL_SCANCODE_W] - keys[canvas.SDL_SCANCODE_S]
        turn_only = keys[canvas.SDL_SCANCODE_SPACE]
        if self.screen == 'opening':
            self.opening.update(dt, horizontal, vertical, turn_only)
            return
        self.update_battery_swap(dt, keys[canvas.SDL_SCANCODE_G])
        if self.puzzle.in_rear_exit:
            self.puzzle.hold_rear_panel(keys[canvas.SDL_SCANCODE_Q], keys[canvas.SDL_SCANCODE_X])
            if self.latch_test_requested:
                self.latch_test_requested = False
                if self.puzzle.at_rear_latch:
                    self.attempt_rear_latch()
        rear_was_open = self.puzzle.rear.sibling_outside
        door_was_open = self.puzzle.door_open
        self.puzzle.update(horizontal, vertical, turn_only, dt, self.transition_room)
        if self.puzzle.room == 'hall' and door_was_open != self.puzzle.door_open:
            self.view.play_sound('lock')
        if self.puzzle.caught:
            self.set_screen('game_over')
            return
        if self.puzzle.rear.sibling_outside and not rear_was_open:
            self.view.play_sound('lock')
            self.message = ''
        if self.puzzle.rear.escaped:
            self.transition(self.show_ending_yard)
            return
        if self.puzzle.in_rear_exit and self.puzzle.rear.latch.learned:
            return
        self.autosave_elapsed += dt
        if self.fade_elapsed is None and self.autosave_elapsed >= AUTOSAVE_INTERVAL:
            self.save(automatic=True)

    def transition_room(self, enter):
        def switch():
            enter()
            self.message = ''
            if self.puzzle.caught:
                self.set_screen('game_over')

        self.transition(switch)

    def draw(self):
        listening = (self.screen == 'play' and self.thought is None
                     and self.fade_elapsed is None and canvas.SDL_GetKeyboardFocus())
        self.view.update_watcher_audio(self.puzzle, listening)
        self.view.draw(self)
        if self.thought:
            self.view.draw_dialogue(self.thought)
        if self.fade_alpha:
            self.view.draw_fade(self.fade_alpha)


def main():
    root = Path(__file__).resolve().parent
    run(LodgeScene(root / 'saves' / 'progress.json'), WIDTH, HEIGHT)


if __name__ == '__main__':
    main()

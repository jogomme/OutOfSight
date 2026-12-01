import pico2d as canvas
from pico2d import pico2d as sdl

from .first_puzzle import HEIGHT, WIDTH
from .framework import run
from .rear_exit import LATCH_POINT, REAR_GATE, SIBLING_START, SIBLING_THRESHOLD, RearExitPuzzle
from .view import ASSETS, GameView


class RearExitProbe:
    screen = 'play'
    show_hints = False
    message = ''

    def __init__(self):
        self.puzzle = RearExitPuzzle()
        self.view = GameView()
        self.test_requested = False
        self.bolt_moved = False
        self.trial_sounds = {}
        self.feedback = ''
        self.elapsed = 0.0

    def handle_event(self, event):
        if event.type != canvas.SDL_KEYDOWN or getattr(event, 'repeat', False):
            return
        if event.key == canvas.SDLK_r:
            self.puzzle.retry()
            self.elapsed = 0.0
            self.bolt_moved = False
            self.feedback = ''
            self.test_requested = False
        elif event.key == canvas.SDLK_e:
            self.test_requested = True
        elif event.key == canvas.SDLK_f:
            self.puzzle.toggle_flashlight()

    def play_trial_sound(self, released):
        if sdl.audio_on:
            if released not in self.trial_sounds:
                cue = 'rear_latch_release' if released else 'rear_latch_bind'
                self.trial_sounds[released] = canvas.load_wav(str(ASSETS / 'art' / f'{cue}.wav'))
            self.trial_sounds[released].play()

    def update(self, dt):
        puzzle = self.puzzle
        if not canvas.SDL_GetKeyboardFocus() or puzzle.caught or puzzle.escaped:
            self.test_requested = False
            puzzle.hold_panel(False, False)
            self.bolt_moved = False
            return
        keys = canvas.SDL_GetKeyboardState(None)
        puzzle.hold_panel(keys[canvas.SDL_SCANCODE_Q], keys[canvas.SDL_SCANCODE_X])
        if puzzle.latch.binds:
            self.bolt_moved = False
        if self.test_requested:
            self.test_requested = False
            if puzzle.at_latch and not puzzle.latch.learned:
                released = puzzle.test_latch()
                self.play_trial_sound(released)
                if released:
                    self.bolt_moved = True
                    self.feedback = '걸쇠가 움직였다. 동생이 방법을 기억했다.'
                else:
                    self.feedback = '쇠가 받이쇠에 긁히며 걸쇠가 멈춘다.'

        horizontal = keys[canvas.SDL_SCANCODE_D] - keys[canvas.SDL_SCANCODE_A]
        vertical = keys[canvas.SDL_SCANCODE_W] - keys[canvas.SDL_SCANCODE_S]
        old_room = puzzle.room
        was_open = puzzle.sibling_outside
        puzzle.update(horizontal, vertical, keys[canvas.SDL_SCANCODE_SPACE], dt)
        self.elapsed += dt
        if puzzle.room != old_room:
            self.bolt_moved = False
            self.feedback = ''
        if puzzle.sibling_outside and not was_open:
            self.view.play_sound('lock')

    def draw_kitchen(self):
        puzzle = self.puzzle
        left, bottom, right, _ = REAR_GATE
        if puzzle.sibling_outside:
            for post in (left, right):
                canvas.draw_rectangle(post - 2, bottom - 5, post + 2, bottom + 2, 174, 164, 117, filled=True)
            canvas.draw_line(left, bottom - 5, right, bottom - 5, 133, 128, 94)
        else:
            canvas.draw_rectangle(left, bottom - 5, right, bottom + 2, 152, 108, 86, filled=True)
        self.view.text(646, 527, '후문', 15)

        x, y = LATCH_POINT
        self.view.text(x - 82, y + 15, '걸쇠 시험 장치', 14)
        panel_y = y - 4 * puzzle.latch.pressure
        canvas.draw_rectangle(x - 8, y - 11, x + 11, y + 12, 114, 92, 67)
        canvas.draw_rectangle(x - 3, panel_y - 4, x + 9, panel_y + 4, 181, 147, 97, filled=True)
        bolt_length = 12 if self.bolt_moved else 4
        canvas.draw_line(x - bolt_length, panel_y, x, panel_y, 223, 200, 146)
        canvas.draw_line(x - 6, y - 8, x - 3, y - 6, 163, 114, 83)

        if not puzzle.sibling_outside:
            start_x, start_y = SIBLING_START
            end_x, end_y = SIBLING_THRESHOLD
            x = round(start_x + (end_x - start_x) * puzzle.crossing)
            y = round(start_y + (end_y - start_y) * puzzle.crossing)
            canvas.draw_rectangle(x - 7, y - 5, x + 7, y + 8, 111, 154, 160, filled=True)
            self.view.text(x - 16, y - 15, '동생', 13)

    def draw(self):
        puzzle = self.puzzle
        self.view.update_watcher_audio(puzzle, not puzzle.caught and not puzzle.escaped
                                       and bool(canvas.SDL_GetKeyboardFocus()))
        self.view.draw_play(self)
        if puzzle.room == 'kitchen':
            self.draw_kitchen()

        if puzzle.caught:
            status = 'Watcher에게 잡혔다. R로 다시 시도'
        elif puzzle.escaped:
            status = '두 사람 모두 후문 통과 완료 · R로 다시 시도'
        elif puzzle.room != 'kitchen':
            status = '기존 출입구로 주방에 돌아가거나 R로 다시 시도'
        elif puzzle.sibling_outside:
            status = '철컥. 동생이 밖에 나갔다. 열린 문턱을 직접 넘자.'
        elif puzzle.retreating:
            status = '시야가 끊겼다. 동생이 물러나는 중이다.'
        elif puzzle.crossing > 0:
            status = '동생이 문으로 이동 중이다. Watcher를 계속 바라보자.'
        elif puzzle.latch.learned:
            status = 'Watcher를 퇴로에서 떼어 놓고 바라보자.'
        else:
            status = '시험 장치 근처에서 Q 밀기 · X 당기기 · E 걸쇠 시험'
        canvas.draw_rectangle(0, 0, WIDTH, 59, 20, 22, 27, filled=True)
        self.view.text(18, 44, status, 17)
        if self.feedback and not puzzle.caught and not puzzle.escaped:
            self.view.text(18, 25, self.feedback, 14)
        self.view.text(18, 9, 'WASD 이동 · Space+WASD 방향 전환 · R 재시도', 13)
        self.view.text(675, 9, f'{self.elapsed:.1f}초', 13)


def main():
    run(RearExitProbe(), WIDTH, HEIGHT)


if __name__ == '__main__':
    main()

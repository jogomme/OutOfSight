import pico2d as canvas

from .ending import REUNION_KEY
from .first_puzzle import HEIGHT, WIDTH, FirstPuzzle
from .gallery import FLASHLIGHT
from .framework import run
from .view import GameView


class RearExitProbe:
    screen = 'play'
    show_hints = False
    message = ''

    def __init__(self):
        self.puzzle = FirstPuzzle()
        self.puzzle.items.append(FLASHLIGHT)
        self.puzzle.record_inspection(REUNION_KEY, 'Reunited', 'Development entry')
        self.puzzle.retry_rear_exit()
        self.view = GameView()
        self.test_requested = False
        self.feedback = ''
        self.elapsed = 0.0

    def handle_event(self, event):
        if event.type != canvas.SDL_KEYDOWN or getattr(event, 'repeat', False):
            return
        if event.key == canvas.SDLK_r:
            self.puzzle.retry_rear_exit()
            self.elapsed = 0.0
            self.feedback = ''
            self.test_requested = False
        elif event.key == canvas.SDLK_e:
            self.test_requested = True
        elif event.key == canvas.SDLK_f:
            self.puzzle.toggle_flashlight()

    def update(self, dt):
        puzzle = self.puzzle
        if not canvas.SDL_GetKeyboardFocus() or puzzle.caught or puzzle.rear.escaped:
            self.test_requested = False
            puzzle.hold_rear_panel(False, False)
            return
        keys = canvas.SDL_GetKeyboardState(None)
        puzzle.hold_rear_panel(keys[canvas.SDL_SCANCODE_Q], keys[canvas.SDL_SCANCODE_X])
        if self.test_requested:
            self.test_requested = False
            if puzzle.at_rear_latch and not puzzle.rear.latch.learned:
                released = puzzle.test_rear_latch()
                self.view.play_sound('rear_latch_release' if released else 'rear_latch_bind')
                if released:
                    self.feedback = '걸쇠가 움직였다. 동생이 방법을 기억했다.'
                else:
                    self.feedback = '쇠가 받이쇠에 긁히며 걸쇠가 멈춘다.'

        horizontal = keys[canvas.SDL_SCANCODE_D] - keys[canvas.SDL_SCANCODE_A]
        vertical = keys[canvas.SDL_SCANCODE_W] - keys[canvas.SDL_SCANCODE_S]
        old_room = puzzle.room
        was_open = puzzle.rear.sibling_outside
        puzzle.update(horizontal, vertical, keys[canvas.SDL_SCANCODE_SPACE], dt)
        self.elapsed += dt
        if puzzle.room != old_room:
            self.feedback = ''
        if puzzle.rear.sibling_outside and not was_open:
            self.view.play_sound('lock')

    def draw(self):
        puzzle = self.puzzle
        self.view.update_watcher_audio(puzzle, not puzzle.caught and not puzzle.rear.escaped
                                       and bool(canvas.SDL_GetKeyboardFocus()))
        self.view.draw_play(self)

        if puzzle.caught:
            status = 'Watcher에게 잡혔다. R로 다시 시도'
        elif puzzle.rear.escaped:
            status = '두 사람 모두 후문 통과 완료 · R로 다시 시도'
        elif puzzle.room != 'kitchen':
            status = '기존 출입구로 주방에 돌아가거나 R로 다시 시도'
        elif puzzle.rear.sibling_outside:
            status = '철컥. 동생이 밖에 나갔다. 열린 문턱을 직접 넘자.'
        elif puzzle.rear.retreating:
            status = '시야가 끊겼다. 동생이 물러나는 중이다.'
        elif puzzle.rear.crossing > 0:
            status = '동생이 문으로 이동 중이다. Watcher를 계속 바라보자.'
        elif puzzle.rear.latch.learned:
            status = 'Watcher를 퇴로에서 떼어 놓고 바라보자.'
        else:
            status = '시험 장치 근처에서 Q 밀기 · X 당기기 · E 걸쇠 시험'
        canvas.draw_rectangle(0, 0, WIDTH, 59, 20, 22, 27, filled=True)
        self.view.text(18, 44, status, 17)
        if self.feedback and not puzzle.caught and not puzzle.rear.escaped:
            self.view.text(18, 25, self.feedback, 14)
        self.view.text(18, 9, 'WASD 이동 · Space+WASD 방향 전환 · R 재시도', 13)
        self.view.text(675, 9, f'{self.elapsed:.1f}초', 13)


def main():
    run(RearExitProbe(), WIDTH, HEIGHT)


if __name__ == '__main__':
    main()

import os
import json
import wave
import math
import struct
import random

from kivy.app import App
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.spinner import Spinner
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line

Window.clearcolor = (0.025, 0.055, 0.045, 1)

LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6)
]

THEMES = {
    "Green": (0.20, 0.92, 0.48, 1),
    "Blue": (0.25, 0.62, 1, 1),
    "Purple": (0.72, 0.42, 1, 1),
    "Orange": (1, 0.58, 0.20, 1)
}

BG = (0.025, 0.055, 0.045, 1)
PANEL = (0.055, 0.105, 0.085, 1)
WHITE = (0.92, 0.98, 0.94, 1)
MUTED = (0.62, 0.73, 0.67, 1)


class Card(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.padding = dp(12)
        self.spacing = dp(8)
        with self.canvas.before:
            Color(*PANEL)
            self.bg = RoundedRectangle(
                pos=self.pos, size=self.size, radius=[dp(18)]
            )
        self.bind(pos=self._update_bg, size=self._update_bg)

    def _update_bg(self, *_):
        self.bg.pos = self.pos
        self.bg.size = self.size


class TicTacToePro(App):
    def build(self):
        self.data_file = os.path.join(self.user_data_dir, "scores.json")
        self.load_data()
        self.create_sounds()

        self.theme = "Green"
        self.mode = "Computer"
        self.level = "Hard"
        self.sound_on = True

        self.board = [""] * 9
        self.turn = "X"
        self.over = False
        self.active = False
        self.root = BoxLayout(
            orientation="vertical",
            padding=[dp(16), dp(14), dp(16), dp(14)],
            spacing=dp(10)
        )
        self.show_home()
        return self.root

    # DATA
    def load_data(self):
        self.data = {
            "x_wins": 0, "o_wins": 0, "draws": 0,
            "history": []
        }
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                self.data.update(saved)
        except (OSError, ValueError, TypeError):
            pass

    def save_data(self):
        try:
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump(self.data, f)
        except OSError:
            pass

    def reset_scores(self, *_):
        self.data = {"x_wins": 0, "o_wins": 0, "draws": 0, "history": []}
        self.save_data()
        self.show_leaderboard()

    # SOUND
    def create_sounds(self):
        self.sounds = {}
        for name, frequency in {"move": 500, "win": 850, "draw": 300}.items():
            path = os.path.join(self.user_data_dir, name + ".wav")
            try:
                rate = 22050
                duration = 0.16 if name == "move" else 0.35
                with wave.open(path, "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(rate)
                    frames = []
                    for i in range(int(rate * duration)):
                        fade = max(0, 1 - i / (rate * duration))
                        sample = int(
                            9000 * fade * math.sin(2 * math.pi * frequency * i / rate)
                        )
                        frames.append(struct.pack("<h", sample))
                    wav.writeframes(b"".join(frames))
                self.sounds[name] = SoundLoader.load(path)
            except Exception:
                self.sounds[name] = None

    def sound(self, name):
        if not self.sound_on:
            return
        try:
            snd = self.sounds.get(name)
            if snd:
                snd.stop()
                snd.play()
        except Exception:
            pass

    # COMMON UI
    def clear_screen(self):
        Clock.unschedule(self.countdown)
        Clock.unschedule(self.computer_move)
        self.root.clear_widgets()

    def heading(self, text, size=25):
        return Label(
            text=text, markup=True, font_size=sp(size),
            color=WHITE, size_hint_y=None, height=dp(54),
            halign="center", valign="middle"
        )

    def make_button(self, text, callback, height=52, accent=None):
        b = Button(
            text=text, size_hint_y=None, height=dp(height),
            background_normal="", background_down="",
            background_color=accent or THEMES[self.theme],
            color=(0.015, 0.035, 0.025, 1),
            bold=True, font_size=sp(16)
        )
        b.bind(on_press=callback)
        return b

    def make_spinner(self, text, values):
        return Spinner(
            text=text, values=values, size_hint_y=None,
            height=dp(48), background_normal="",
            background_color=(0.12, 0.20, 0.16, 1),
            color=WHITE, font_size=sp(15)
        )

    def stat_card(self, caption, value):
        box = Card(orientation="vertical", size_hint_y=None, height=dp(82))
        box.add_widget(Label(text=str(value), font_size=sp(24),
                             bold=True, color=THEMES[self.theme]))
        box.add_widget(Label(text=caption, font_size=sp(11), color=MUTED))
        return box

    # HOME
    def show_home(self, *_):
        self.clear_screen()
        self.active = False

        self.root.add_widget(Widget(size_hint_y=None, height=dp(4)))
        self.root.add_widget(self.heading(
            "[b]TIC TAC TOE[/b]\n[color=35EB83]PRO MAX 5.0[/color]", 29
        ))
        self.root.add_widget(Label(
            text="THINK • PLAY • WIN", color=MUTED,
            font_size=sp(12), size_hint_y=None, height=dp(25)
        ))

        stats = GridLayout(cols=3, spacing=dp(8), size_hint_y=None, height=dp(88))
        stats.add_widget(self.stat_card("X WINS", self.data["x_wins"]))
        stats.add_widget(self.stat_card("O WINS", self.data["o_wins"]))
        stats.add_widget(self.stat_card("DRAWS", self.data["draws"]))
        self.root.add_widget(stats)

        settings = Card(orientation="vertical", size_hint_y=None, height=dp(210))
        settings.add_widget(Label(
            text="[b]GAME SETTINGS[/b]", markup=True, color=WHITE,
            size_hint_y=None, height=dp(28), font_size=sp(15)
        ))

        self.mode_box = self.make_spinner(self.mode, ("Computer", "2 Players"))
        self.level_box = self.make_spinner(self.level, ("Easy", "Medium", "Hard"))
        self.theme_box = self.make_spinner(self.theme, ("Green", "Blue", "Purple", "Orange"))
        settings.add_widget(self.mode_box)
        settings.add_widget(self.level_box)
        settings.add_widget(self.theme_box)
        self.root.add_widget(settings)

        self.root.add_widget(self.make_button("▶  START GAME", self.start_game, 58))
        self.root.add_widget(self.make_button(
            "🏆  LEADERBOARD & HISTORY", self.show_leaderboard, 50,
            (0.22, 0.38, 0.30, 1)
        ))
        self.root.add_widget(self.make_button(
            "SOUND: ON" if self.sound_on else "SOUND: OFF",
            self.toggle_sound, 42, (0.16, 0.25, 0.20, 1)
        ))
        self.root.add_widget(Label(
            text="Made to play. Built to improve.",
            color=MUTED, font_size=sp(11), size_hint_y=None, height=dp(24)
        ))

    def toggle_sound(self, *_):
        self.sound_on = not self.sound_on
        self.show_home()

    # GAME
    def start_game(self, *_):
        self.mode = self.mode_box.text
        self.level = self.level_box.text
        self.theme = self.theme_box.text
        self.board = [""] * 9
        self.turn = "X"
        self.over = False
        self.active = False
        self.clear_screen()

        self.root.add_widget(self.heading("[b]TIC TAC TOE PRO MAX[/b]", 22))
        self.status = Label(
            text="GET READY!", color=THEMES[self.theme],
            font_size=sp(23), bold=True, size_hint_y=None, height=dp(48)
        )
        self.root.add_widget(self.status)

        self.grid = GridLayout(cols=3, spacing=dp(8), size_hint_y=1)
        self.cells = []
        for i in range(9):
            cell = Button(
                text="", font_size=sp(52), bold=True,
                color=(0.015, 0.025, 0.02, 1),
                background_normal="", background_down="",
                background_color=(0.16, 0.27, 0.21, 1)
            )
            cell.bind(on_press=lambda btn, n=i: self.player_move(n))
            self.cells.append(cell)
            self.grid.add_widget(cell)
        self.root.add_widget(self.grid)

        self.root.add_widget(self.make_button("↻  NEW GAME", self.restart, 50))
        self.root.add_widget(self.make_button(
            "⌂  HOME", self.show_home, 46, (0.16, 0.25, 0.20, 1)
        ))

        self.count = 3
        Clock.schedule_interval(self.countdown, 0.65)

    def countdown(self, dt):
        if self.count > 0:
            self.status.text = str(self.count)
            self.count -= 1
            return True
        self.status.text = "YOUR TURN  •  X"
        self.active = True
        return False

    def restart(self, *_):
        self.start_game()

    def player_move(self, i):
        if not self.active or self.over or self.board[i] != "":
            return
        if self.mode == "Computer" and self.turn == "O":
            return
        self.place(i, self.turn)
        if self.over:
            return
        if self.mode == "Computer":
            self.turn = "O"
            self.status.text = "COMPUTER THINKING..."
            Clock.schedule_once(self.computer_move, 0.45)
        else:
            self.turn = "O" if self.turn == "X" else "X"
            self.status.text = self.turn + "'S TURN"

    def place(self, i, player):
        self.board[i] = player
        cell = self.cells[i]
        cell.text = player
        cell.color = (0.02, 0.025, 0.02, 1)
        cell.background_color = THEMES[self.theme] if player == "X" else (0.70, 0.82, 0.74, 1)
        self.sound("move")
        cell.opacity = 0.35
        Animation(opacity=1, duration=0.22).start(cell)

        if self.winner(player):
            self.finish(player)
        elif "" not in self.board:
            self.over = True
            self.active = False
            self.data["draws"] += 1
            self.data["history"].append("Draw")
            self.status.text = "IT'S A DRAW!"
            self.sound("draw")
            self.save_data()

    # COMPUTER AI
    def computer_move(self, dt):
        if self.over or not self.active:
            return
        empty = [i for i in range(9) if self.board[i] == ""]
        if not empty:
            return
        if self.level == "Easy":
            move = random.choice(empty)
        elif self.level == "Medium":
            move = self.medium_move()
        else:
            move = self.best_move()
        self.place(move, "O")
        if not self.over:
            self.turn = "X"
            self.status.text = "YOUR TURN  •  X"

    def medium_move(self):
        move = self.find_move("O")
        if move is None:
            move = self.find_move("X")
        if move is None:
            move = random.choice([i for i in range(9) if self.board[i] == ""])
        return move

    def find_move(self, player):
        for i in range(9):
            if self.board[i] == "":
                self.board[i] = player
                result = self.winner(player)
                self.board[i] = ""
                if result:
                    return i
        return None

    def best_move(self):
        best, choice = -100, None
        for i in range(9):
            if self.board[i] == "":
                self.board[i] = "O"
                score = self.minimax(0, False)
                self.board[i] = ""
                if score > best:
                    best, choice = score, i
        return choice

    def minimax(self, depth, maximizing):
        if self.winner("O"):
            return 10 - depth
        if self.winner("X"):
            return depth - 10
        if "" not in self.board:
            return 0
        if maximizing:
            best = -100
            for i in range(9):
                if self.board[i] == "":
                    self.board[i] = "O"
                    best = max(best, self.minimax(depth + 1, False))
                    self.board[i] = ""
            return best
        best = 100
        for i in range(9):
            if self.board[i] == "":
                self.board[i] = "X"
                best = min(best, self.minimax(depth + 1, True))
                self.board[i] = ""
        return best

    # RESULTS
    def winner(self, player):
        return any(all(self.board[i] == player for i in line) for line in LINES)

    def finish(self, player):
        self.over = True
        self.active = False
        winning_line = next(
            line for line in LINES
            if all(self.board[i] == player for i in line)
        )
        for i in winning_line:
            self.cells[i].background_color = (0.30, 0.95, 0.48, 1)

        if player == "X":
            self.data["x_wins"] += 1
            message = "YOU WIN!" if self.mode == "Computer" else "PLAYER X WINS!"
        else:
            self.data["o_wins"] += 1
            message = "COMPUTER WINS!" if self.mode == "Computer" else "PLAYER O WINS!"

        self.status.text = "★  " + message + "  ★"
        self.data["history"].append(message)
        self.data["history"] = self.data["history"][-15:]
        self.sound("win")
        self.save_data()

    # LEADERBOARD
    def show_leaderboard(self, *_):
        self.clear_screen()
        self.active = False
        self.root.add_widget(self.heading("[b]LEADERBOARD[/b]", 27))
        records = (
            f"PLAYER X WINS:  {self.data['x_wins']}\n\n"
            f"PLAYER O WINS:  {self.data['o_wins']}\n\n"
            f"DRAWS:  {self.data['draws']}\n\n"
            "[b]RECENT MATCHES[/b]\n"
        )
        history = self.data.get("history", [])
        if history:
            records += "\n".join("• " + item for item in reversed(history))
        else:
            records += "\nNo matches played yet."
        panel = Card(orientation="vertical")
        panel.add_widget(Label(
            text=records, markup=True, color=WHITE,
            font_size=sp(17), halign="center", valign="middle"
        ))
        self.root.add_widget(panel)
        self.root.add_widget(self.make_button("RESET SCORES", self.confirm_reset, 48,
                                               (0.75, 0.30, 0.25, 1)))
        self.root.add_widget(self.make_button("BACK HOME", self.show_home, 50))

    def confirm_reset(self, *_):
        self.data = {"x_wins": 0, "o_wins": 0, "draws": 0, "history": []}
        self.save_data()
        self.show_leaderboard()


if __name__ == "__main__":
    TicTacToePro().run()

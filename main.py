"""Точка входа приложения «Игры с turtle для малышей (и не только)»."""

from __future__ import annotations

import turtle
from typing import Callable, Protocol

from games.memory import TIME_LIMITS, MemoryGame
from games.tictactoe import TicTacToeGame
from ui import (
    BG_COLOR,
    DIVIDER_COLOR,
    GOLD_COLOR,
    MUTED_TEXT_COLOR,
    SUCCESS_COLOR,
    SURFACE_COLOR,
    TEXT_COLOR,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    Button,
    ButtonVariant,
    create_pen,
    draw_rect,
    draw_text,
    get_memory_record,
    reset_pen,
)


# === Интерфейс экранов приложения ===


class ScreenView(Protocol):
    """Единый интерфейс экранов для менеджера переключений."""

    def start(self) -> None: ...

    def cleanup(self) -> None: ...


# === Отрисовка пасхалки: черепашка-талисман ===


def _draw_circle_part(
    pen: turtle.Turtle,
    cx: float,
    cy: float,
    radius: float,
    fill_color: str,
    border_color: str,
) -> None:
    """Рисует закрашенную окружность для элементов черепашки-талисмана."""
    pen.penup()
    pen.setheading(0)
    pen.pensize(1.5)
    pen.pencolor(border_color)
    pen.fillcolor(fill_color)
    pen.goto(cx, cy - radius)
    pen.pendown()
    pen.begin_fill()
    pen.circle(radius)
    pen.end_fill()
    pen.penup()


def draw_turtle_mascot(pen: turtle.Turtle, cx: float, cy: float) -> None:
    """Рисует небольшого талисмана-черепашку средствами стандартного turtle."""
    shell_color = SUCCESS_COLOR
    skin_color = "#6EE7B7"
    outline = "#065F46"

    # Лапки и хвостик
    for dx, dy in ((-14, 12), (-14, -12), (14, 12), (14, -12)):
        _draw_circle_part(pen, cx + dx, cy + dy, 5, skin_color, outline)
    # Голова
    _draw_circle_part(pen, cx + 22, cy, 8, skin_color, outline)
    # Панцирь
    _draw_circle_part(pen, cx, cy, 16, shell_color, outline)
    # Глазок
    _draw_circle_part(pen, cx + 25, cy + 2, 2, TEXT_COLOR, TEXT_COLOR)


# === Экран 1: Главное меню ===


class MainMenu:
    """Главное меню приложения с выбором игры, выходом и секретной пасхалкой."""

    TITLE_CLICKS_FOR_EASTER_EGG = 5

    def __init__(
        self,
        screen: turtle.Screen,
        on_open_memory: Callable[[], None],
        on_open_tictactoe: Callable[[], None],
        on_exit: Callable[[], None],
    ) -> None:
        self.screen = screen
        self.pen = create_pen()
        self.is_active = False
        self.title_clicks = 0
        self.mascot_unlocked = False

        self.buttons = [
            Button(
                label="Найди пару",
                x=0,
                y=24,
                width=270,
                height=52,
                callback=on_open_memory,
                variant=ButtonVariant.PRIMARY,
                font_size=14,
            ),
            Button(
                label="Крестики-нолики",
                x=0,
                y=-46,
                width=270,
                height=52,
                callback=on_open_tictactoe,
                variant=ButtonVariant.PRIMARY,
                font_size=14,
            ),
            Button(
                label="Выход",
                x=0,
                y=-128,
                width=270,
                height=46,
                callback=on_exit,
                variant=ButtonVariant.SECONDARY,
                font_size=13,
            ),
        ]

    def start(self) -> None:
        """Отрисовывает главное меню и подключает обработчик кликов."""
        self.is_active = True
        self.screen.onscreenclick(self.handle_click)
        self._draw()

    def cleanup(self) -> None:
        """Отключает обработчик кликов и очищает холст меню."""
        self.is_active = False
        self.screen.onscreenclick(None)
        reset_pen(self.pen)
        self.screen.update()

    def toggle_mascot(self) -> None:
        """Переключает отображение секретного талисмана-черепашки."""
        if not self.is_active:
            return
        self.mascot_unlocked = not self.mascot_unlocked
        self.title_clicks = 0
        self._draw()

    def _draw(self) -> None:
        """Рисует карточку меню, заголовок, кнопки и подсказку горячих клавиш."""
        reset_pen(self.pen)

        draw_rect(
            self.pen,
            center_x=0,
            center_y=-8,
            width=450,
            height=414,
            fill_color=SURFACE_COLOR,
            border_color=DIVIDER_COLOR,
            border_width=1.5,
        )

        draw_text(
            self.pen,
            x=0,
            y=138,
            text="Игры с turtle",
            color=TEXT_COLOR,
            size=26,
            weight="bold",
            align="center",
            v_center=True,
        )

        if self.mascot_unlocked:
            subtitle = "Пасхалка найдена! Привет от Черепашки :)"
            subtitle_color = GOLD_COLOR
            draw_turtle_mascot(self.pen, 156, 138)
        else:
            subtitle = "Для малышей и не только"
            subtitle_color = MUTED_TEXT_COLOR

        draw_text(
            self.pen,
            x=0,
            y=96,
            text=subtitle,
            color=subtitle_color,
            size=12,
            weight="bold" if self.mascot_unlocked else "normal",
            align="center",
            v_center=True,
        )

        for button in self.buttons:
            button.draw(self.pen)

        draw_text(
            self.pen,
            x=0,
            y=-248,
            text="Горячие клавиши в игре: R — рестарт, Esc — в меню",
            color=MUTED_TEXT_COLOR,
            size=10,
            weight="normal",
            align="center",
            v_center=True,
        )

        self.screen.update()

    def handle_click(self, x: float, y: float) -> None:
        """Обрабатывает клики по кнопкам меню и пасхальные нажатия по заголовку."""
        if not self.is_active:
            return

        # 5 кликов по заголовку «Игры с turtle» открывают секретного талисмана
        if -150 <= x <= 150 and 112 <= y <= 164:
            self.title_clicks += 1
            if self.title_clicks >= self.TITLE_CLICKS_FOR_EASTER_EGG:
                self.toggle_mascot()
            return

        for button in self.buttons:
            if button.contains(x, y):
                button.callback()
                return


# === Экран 2: Настройка игры «Найди пару» ===


class MemorySetupScreen:
    """Экран выбора сложности и режима времени для игры «Найди пару»."""

    def __init__(
        self,
        screen: turtle.Screen,
        on_start_game: Callable[[int, bool], None],
        on_back: Callable[[], None],
    ) -> None:
        self.screen = screen
        self.on_start_game = on_start_game
        self.on_back = on_back
        self.pen = create_pen()
        self.is_active = False

        self.selected_size = 4
        self.timed_mode = False
        self.buttons: list[Button] = []

    def _build_buttons(self) -> list[Button]:
        """Формирует прямоугольные кнопки настроек под текущие параметры."""
        time_sec = TIME_LIMITS[self.selected_size]
        return [
            Button(
                label="4×4 (8 пар)",
                x=-96,
                y=42,
                width=176,
                height=44,
                callback=lambda: self._set_size(4),
                variant=(
                    ButtonVariant.TOGGLE_ACTIVE
                    if self.selected_size == 4
                    else ButtonVariant.SECONDARY
                ),
                font_size=12,
            ),
            Button(
                label="6×6 (18 пар)",
                x=96,
                y=42,
                width=176,
                height=44,
                callback=lambda: self._set_size(6),
                variant=(
                    ButtonVariant.TOGGLE_ACTIVE
                    if self.selected_size == 6
                    else ButtonVariant.SECONDARY
                ),
                font_size=12,
            ),
            Button(
                label="Без времени",
                x=-96,
                y=-52,
                width=176,
                height=44,
                callback=lambda: self._set_timed(False),
                variant=(
                    ButtonVariant.TOGGLE_ACTIVE
                    if not self.timed_mode
                    else ButtonVariant.SECONDARY
                ),
                font_size=12,
            ),
            Button(
                label=f"На время ({time_sec} с)",
                x=96,
                y=-52,
                width=176,
                height=44,
                callback=lambda: self._set_timed(True),
                variant=(
                    ButtonVariant.TOGGLE_ACTIVE
                    if self.timed_mode
                    else ButtonVariant.SECONDARY
                ),
                font_size=12,
            ),
            Button(
                label="Назад",
                x=-112,
                y=-156,
                width=144,
                height=48,
                callback=self.on_back,
                variant=ButtonVariant.SECONDARY,
                font_size=12,
            ),
            Button(
                label="Начать игру",
                x=74,
                y=-156,
                width=200,
                height=48,
                callback=lambda: self.on_start_game(self.selected_size, self.timed_mode),
                variant=ButtonVariant.PRIMARY,
                font_size=13,
            ),
        ]

    def _set_size(self, size: int) -> None:
        if self.selected_size == size:
            return
        self.selected_size = size
        self._draw()

    def _set_timed(self, timed: bool) -> None:
        if self.timed_mode == timed:
            return
        self.timed_mode = timed
        self._draw()

    def start(self) -> None:
        """Активирует экран выбора режима и рисует интерфейс."""
        self.is_active = True
        self.screen.onscreenclick(self.handle_click)
        self._draw()

    def cleanup(self) -> None:
        """Отключает обработчик кликов и очищает холст."""
        self.is_active = False
        self.screen.onscreenclick(None)
        reset_pen(self.pen)
        self.screen.update()

    def _draw(self) -> None:
        """Отрисовывает карточку настройки режима игры «Найди пару»."""
        reset_pen(self.pen)
        self.buttons = self._build_buttons()

        draw_rect(
            self.pen,
            center_x=0,
            center_y=-4,
            width=480,
            height=454,
            fill_color=SURFACE_COLOR,
            border_color=DIVIDER_COLOR,
            border_width=1.5,
        )
        draw_text(
            self.pen,
            x=0,
            y=172,
            text="Найди пару",
            color=TEXT_COLOR,
            size=24,
            weight="bold",
            align="center",
            v_center=True,
        )
        draw_text(
            self.pen,
            x=0,
            y=136,
            text="Выберите размер поля и режим игры",
            color=MUTED_TEXT_COLOR,
            size=12,
            weight="normal",
            align="center",
            v_center=True,
        )
        draw_text(
            self.pen,
            x=-184,
            y=86,
            text="Размер поля",
            color=TEXT_COLOR,
            size=12,
            weight="bold",
            align="left",
            v_center=True,
        )
        draw_text(
            self.pen,
            x=-184,
            y=-8,
            text="Режим времени",
            color=TEXT_COLOR,
            size=12,
            weight="bold",
            align="left",
            v_center=True,
        )

        best_moves = get_memory_record(self.selected_size, self.timed_mode)
        record_text = (
            f"Личный рекорд режима: {best_moves} ходов"
            if best_moves is not None
            else "Рекорд для этого режима ещё не установлен"
        )
        draw_text(
            self.pen,
            x=0,
            y=-104,
            text=record_text,
            color=GOLD_COLOR if best_moves is not None else MUTED_TEXT_COLOR,
            size=11,
            weight="bold" if best_moves is not None else "normal",
            align="center",
            v_center=True,
        )

        for button in self.buttons:
            button.draw(self.pen)

        self.screen.update()

    def handle_click(self, x: float, y: float) -> None:
        """Обрабатывает нажатия на кнопки настройки режима."""
        if not self.is_active:
            return

        for button in self.buttons:
            if button.contains(x, y):
                button.callback()
                return


# === Экран 3: Настройка игры «Крестики-нолики» ===


class TicTacToeSetupScreen:
    """Экран выбора режима и стороны для игры «Крестики-нолики»."""

    MODE_DESCRIPTIONS: dict[str, str] = {
        "pvp": "Игра вдвоём по очереди на одном экране (X ходит первым)",
        "bot_easy": "Бот ищет победу и блокирует, но ошибается в сложных позициях",
        "bot_hard": "Бот на алгоритме Минимакс — обыграть невозможно!",
    }

    def __init__(
        self,
        screen: turtle.Screen,
        on_start_game: Callable[[str, str], None],
        on_back: Callable[[], None],
    ) -> None:
        self.screen = screen
        self.on_start_game = on_start_game
        self.on_back = on_back
        self.pen = create_pen()
        self.is_active = False

        self.selected_mode = "pvp"
        self.selected_side = "X"
        self.buttons: list[Button] = []

    def _is_bot_mode(self) -> bool:
        return self.selected_mode in ("bot_easy", "bot_hard")

    def _build_buttons(self) -> list[Button]:
        buttons = [
            Button(
                label="2 игрока",
                x=-146,
                y=64,
                width=134,
                height=46,
                callback=lambda: self._set_mode("pvp"),
                variant=(
                    ButtonVariant.TOGGLE_ACTIVE
                    if self.selected_mode == "pvp"
                    else ButtonVariant.SECONDARY
                ),
                font_size=11,
            ),
            Button(
                label="Бот (Лёгкий)",
                x=0,
                y=64,
                width=134,
                height=46,
                callback=lambda: self._set_mode("bot_easy"),
                variant=(
                    ButtonVariant.TOGGLE_ACTIVE
                    if self.selected_mode == "bot_easy"
                    else ButtonVariant.SECONDARY
                ),
                font_size=11,
            ),
            Button(
                label="Бот (Умный)",
                x=146,
                y=64,
                width=134,
                height=46,
                callback=lambda: self._set_mode("bot_hard"),
                variant=(
                    ButtonVariant.TOGGLE_ACTIVE
                    if self.selected_mode == "bot_hard"
                    else ButtonVariant.SECONDARY
                ),
                font_size=11,
            ),
        ]

        if self._is_bot_mode():
            buttons.extend(
                [
                    Button(
                        label="За X (1-й ход)",
                        x=-98,
                        y=-58,
                        width=180,
                        height=44,
                        callback=lambda: self._set_side("X"),
                        variant=(
                            ButtonVariant.TOGGLE_ACTIVE
                            if self.selected_side == "X"
                            else ButtonVariant.SECONDARY
                        ),
                        font_size=11,
                    ),
                    Button(
                        label="За O (2-й ход)",
                        x=98,
                        y=-58,
                        width=180,
                        height=44,
                        callback=lambda: self._set_side("O"),
                        variant=(
                            ButtonVariant.TOGGLE_ACTIVE
                            if self.selected_side == "O"
                            else ButtonVariant.SECONDARY
                        ),
                        font_size=11,
                    ),
                ]
            )

        buttons.extend(
            [
                Button(
                    label="Назад",
                    x=-108,
                    y=-144,
                    width=144,
                    height=48,
                    callback=self.on_back,
                    variant=ButtonVariant.SECONDARY,
                    font_size=12,
                ),
                Button(
                    label="Начать игру",
                    x=74,
                    y=-144,
                    width=192,
                    height=48,
                    callback=lambda: self.on_start_game(
                        self.selected_mode,
                        self.selected_side,
                    ),
                    variant=ButtonVariant.PRIMARY,
                    font_size=13,
                ),
            ]
        )
        return buttons

    def _set_mode(self, mode: str) -> None:
        if self.selected_mode == mode:
            return
        self.selected_mode = mode
        self._draw()

    def _set_side(self, side: str) -> None:
        if self.selected_side == side:
            return
        self.selected_side = side
        self._draw()

    def start(self) -> None:
        """Активирует экран выбора режима и рисует интерфейс."""
        self.is_active = True
        self.screen.onscreenclick(self.handle_click)
        self._draw()

    def cleanup(self) -> None:
        """Отключает обработчик кликов и очищает холст."""
        self.is_active = False
        self.screen.onscreenclick(None)
        reset_pen(self.pen)
        self.screen.update()

    def _draw(self) -> None:
        """Отрисовывает карточку выбора режима и стороны игры «Крестики-нолики»."""
        reset_pen(self.pen)
        self.buttons = self._build_buttons()

        draw_rect(
            self.pen,
            center_x=0,
            center_y=-4,
            width=490,
            height=424,
            fill_color=SURFACE_COLOR,
            border_color=DIVIDER_COLOR,
            border_width=1.5,
        )
        draw_text(
            self.pen,
            x=0,
            y=158,
            text="Крестики-нолики",
            color=TEXT_COLOR,
            size=24,
            weight="bold",
            align="center",
            v_center=True,
        )
        draw_text(
            self.pen,
            x=0,
            y=120,
            text="Выберите режим игры",
            color=MUTED_TEXT_COLOR,
            size=12,
            weight="normal",
            align="center",
            v_center=True,
        )
        draw_text(
            self.pen,
            x=0,
            y=18,
            text=self.MODE_DESCRIPTIONS[self.selected_mode],
            color=MUTED_TEXT_COLOR,
            size=11,
            weight="normal",
            align="center",
            v_center=True,
        )

        if self._is_bot_mode():
            draw_text(
                self.pen,
                x=0,
                y=-20,
                text="Ваша сторона",
                color=TEXT_COLOR,
                size=12,
                weight="bold",
                align="center",
                v_center=True,
            )
        else:
            draw_text(
                self.pen,
                x=0,
                y=-56,
                text="Игрок 1 играет за X, Игрок 2 — за O",
                color=MUTED_TEXT_COLOR,
                size=11,
                weight="normal",
                align="center",
                v_center=True,
            )

        for button in self.buttons:
            button.draw(self.pen)

        self.screen.update()

    def handle_click(self, x: float, y: float) -> None:
        """Обрабатывает нажатия на кнопки выбора режима."""
        if not self.is_active:
            return

        for button in self.buttons:
            if button.contains(x, y):
                button.callback()
                return


# === Менеджер экранов и главного цикла ===


class ScreenManager:
    """Управляет единым окном Screen, переключением экранов и клавиатурой."""

    def __init__(self) -> None:
        self.screen = turtle.Screen()
        self.screen.setup(width=WINDOW_WIDTH, height=WINDOW_HEIGHT)
        self.screen.title("Игры с turtle для малышей (и не только)")
        self.screen.bgcolor(BG_COLOR)
        self.screen.tracer(0)

        # Фиксируем размер окна, чтобы координаты кликов не смещались
        try:
            root = self.screen.getcanvas().winfo_toplevel()
            root.resizable(False, False)
        except Exception:
            pass

        self.menu_screen = MainMenu(
            screen=self.screen,
            on_open_memory=lambda: self.switch_to("memory_setup"),
            on_open_tictactoe=lambda: self.switch_to("tictactoe_setup"),
            on_exit=self.exit_app,
        )
        self.memory_game = MemoryGame(
            screen=self.screen,
            on_exit_to_menu=lambda: self.switch_to("menu"),
        )
        self.tictactoe_game = TicTacToeGame(
            screen=self.screen,
            on_exit_to_menu=lambda: self.switch_to("menu"),
        )

        self.screens: dict[str, ScreenView] = {
            "menu": self.menu_screen,
            "memory_setup": MemorySetupScreen(
                screen=self.screen,
                on_start_game=self.start_memory,
                on_back=lambda: self.switch_to("menu"),
            ),
            "memory": self.memory_game,
            "tictactoe_setup": TicTacToeSetupScreen(
                screen=self.screen,
                on_start_game=self.start_tictactoe,
                on_back=lambda: self.switch_to("menu"),
            ),
            "tictactoe": self.tictactoe_game,
        }
        self.active_screen: ScreenView | None = None
        self.active_name: str = ""
        self._bind_hotkeys()

    def _bind_hotkeys(self) -> None:
        """Регистрирует клавиатурные сокращения и пасхалки."""
        self.screen.listen()
        self.screen.onkey(self._on_key_restart, "r")
        self.screen.onkey(self._on_key_restart, "R")
        self.screen.onkey(self._on_key_escape, "Escape")
        self.screen.onkey(self._on_key_peek, "p")
        self.screen.onkey(self._on_key_peek, "P")
        self.screen.onkey(self._on_key_mascot, "t")
        self.screen.onkey(self._on_key_mascot, "T")

    def _on_key_restart(self) -> None:
        """Перезапускает активную игру по клавише R."""
        if self.active_name == "memory":
            self.memory_game.reset()
        elif self.active_name == "tictactoe":
            self.tictactoe_game.reset()

    def _on_key_escape(self) -> None:
        """Возвращает пользователя в главное меню по клавише Esc."""
        if self.active_name != "menu":
            self.switch_to("menu")

    def _on_key_peek(self) -> None:
        """Активирует секретный просмотр карточек в игре «Найди пару» по клавише P."""
        if self.active_name == "memory":
            self.memory_game.trigger_secret_peek()

    def _on_key_mascot(self) -> None:
        """Переключает пасхалку в главном меню по клавише T."""
        if self.active_name == "menu":
            self.menu_screen.toggle_mascot()

    def start_memory(self, grid_size: int, timed_mode: bool) -> None:
        """Применяет выбранные настройки и запускает игру «Найди пару»."""
        self.memory_game.configure(grid_size=grid_size, timed_mode=timed_mode)
        self.switch_to("memory")

    def start_tictactoe(self, mode: str, player_symbol: str = "X") -> None:
        """Применяет выбранный режим и сторону игрока и запускает «Крестики-нолики»."""
        self.tictactoe_game.configure(mode=mode, player_symbol=player_symbol)
        self.switch_to("tictactoe")

    def switch_to(self, name: str) -> None:
        """Корректно закрывает текущий экран и запускает выбранный."""
        if self.active_screen is not None:
            self.active_screen.cleanup()

        self.screen.onscreenclick(None)
        self.active_name = name
        self.active_screen = self.screens[name]
        self.active_screen.start()

    def exit_app(self) -> None:
        """Очищает активный экран и закрывает окно приложения."""
        if self.active_screen is not None:
            self.active_screen.cleanup()
        self.screen.bye()

    def run(self) -> None:
        """Запускает главный цикл приложения."""
        self.switch_to("menu")
        try:
            self.screen.mainloop()
        except (turtle.Terminator, KeyboardInterrupt):
            pass


def main() -> None:
    """Точка входа для запуска приложения."""
    app = ScreenManager()
    app.run()


if __name__ == "__main__":
    main()

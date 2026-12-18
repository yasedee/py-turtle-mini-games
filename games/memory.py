"""Игра «Найди пару» (Мемори) с режимом на время, комбо и рекордами."""

from __future__ import annotations

import math
import random
import turtle
from typing import Callable

from ui import (
    ACCENT_COLOR,
    ACCENT_SOFT_BORDER,
    ACCENT_SOFT_COLOR,
    DANGER_COLOR,
    GOLD_COLOR,
    MUTED_TEXT_COLOR,
    SUCCESS_COLOR,
    SUCCESS_SOFT_COLOR,
    SURFACE_COLOR,
    TEXT_COLOR,
    Button,
    ButtonVariant,
    GridBoard,
    ResultModal,
    TopHUD,
    create_pen,
    draw_line,
    draw_rect,
    draw_text,
    reset_pen,
    update_memory_record,
)


# === Константы игры ===

TIME_LIMITS: dict[int, int] = {
    4: 60,
    6: 120,
}
COMBO_TIME_BONUS = 3
MISMATCH_DELAY_MS = 850
PEEK_DELAY_MS = 700
FAST_WIN_THRESHOLD: dict[int, int] = {
    4: 10,
    6: 24,
}

# 18 узнаваемых цветных геометрических фигур (8 для 4x4, 18 для 6x6)
CARD_SYMBOLS: tuple[tuple[str, str], ...] = (
    ("circle", "#EF4444"),
    ("square", "#3B82F6"),
    ("triangle", "#10B981"),
    ("diamond", "#8B5CF6"),
    ("star", "#F59E0B"),
    ("cross", "#EC4899"),
    ("hexagon", "#06B6D4"),
    ("ring", "#6366F1"),
    ("heart", "#E11D48"),
    ("moon", "#1D4ED8"),
    ("arrow", "#059669"),
    ("house", "#D97706"),
    ("sun", "#F97316"),
    ("crown", "#CA8A04"),
    ("hourglass", "#7C3AED"),
    ("bowtie", "#0D9488"),
    ("target", "#2563EB"),
    ("pentagon", "#DB2777"),
)


# === Чистая игровая логика (отделена от отрисовки) ===


def create_deck(rows: int, cols: int) -> list[list[int]]:
    """Создаёт перемешанную матрицу rows x cols с парами идентификаторов фигур."""
    total_cards = rows * cols
    if total_cards % 2 != 0:
        raise ValueError("Количество карточек на поле должно быть чётным.")

    num_pairs = total_cards // 2
    if num_pairs > len(CARD_SYMBOLS):
        raise ValueError("Недостаточно уникальных фигур для выбранного размера поля.")

    indices = list(range(num_pairs)) * 2
    random.shuffle(indices)

    return [indices[r * cols : (r + 1) * cols] for r in range(rows)]


def is_pair_match(
    deck: list[list[int]],
    first: tuple[int, int],
    second: tuple[int, int],
) -> bool:
    """Проверяет, совпадают ли две разные открытые карточки."""
    if first == second:
        return False
    r1, c1 = first
    r2, c2 = second
    return deck[r1][c1] == deck[r2][c2]


def is_memory_won(matched_pairs: int, total_pairs: int) -> bool:
    """Возвращает True, если найдены все пары карточек."""
    return matched_pairs >= total_pairs


def is_time_expired(time_left: int) -> bool:
    """Возвращает True, если отведённое время вышло."""
    return time_left <= 0


# === Векторная отрисовка геометрических фигур (math + turtle) ===


def _draw_polygon(
    pen: turtle.Turtle,
    cx: float,
    cy: float,
    radius: float,
    points: list[tuple[float, float]],
    color: str,
) -> None:
    """Рисует закрашенный многоугольник по нормализованным координатам."""
    pen.penup()
    pen.pencolor(color)
    pen.fillcolor(color)
    first_x, first_y = points[0]
    pen.goto(cx + first_x * radius, cy + first_y * radius)
    pen.begin_fill()
    for dx, dy in points[1:]:
        pen.goto(cx + dx * radius, cy + dy * radius)
    pen.goto(cx + first_x * radius, cy + first_y * radius)
    pen.end_fill()


def _draw_filled_circle(
    pen: turtle.Turtle,
    cx: float,
    cy: float,
    radius: float,
    color: str,
) -> None:
    """Рисует закрашенный круг с центром в (cx, cy)."""
    pen.penup()
    pen.setheading(0)
    pen.pencolor(color)
    pen.fillcolor(color)
    pen.goto(cx, cy - radius)
    pen.begin_fill()
    pen.circle(radius)
    pen.end_fill()


def _regular_polygon_points(sides: int, scale: float = 0.92) -> list[tuple[float, float]]:
    """Вычисляет вершины правильного многоугольника с вершиной вверх."""
    points: list[tuple[float, float]] = []
    start_angle = math.pi / 2
    for i in range(sides):
        angle = start_angle + 2 * math.pi * i / sides
        points.append((math.cos(angle) * scale, math.sin(angle) * scale))
    return points


def _star_points(outer_r: float = 1.0, inner_r: float = 0.42) -> list[tuple[float, float]]:
    """Вычисляет вершины пятиконечной звезды."""
    points: list[tuple[float, float]] = []
    start_angle = math.pi / 2
    for i in range(10):
        angle = start_angle + math.pi * i / 5
        r = outer_r if i % 2 == 0 else inner_r
        points.append((math.cos(angle) * r, math.sin(angle) * r))
    return points


def draw_card_symbol(
    pen: turtle.Turtle,
    symbol_index: int,
    cx: float,
    cy: float,
    card_size: float,
    card_bg: str,
) -> None:
    """Рисует геометрическую фигуру карточки в точке (cx, cy)."""
    shape, color = CARD_SYMBOLS[symbol_index]
    r = card_size * 0.29

    if shape == "circle":
        _draw_filled_circle(pen, cx, cy, r * 0.9, color)
    elif shape == "square":
        draw_rect(
            pen,
            center_x=cx,
            center_y=cy,
            width=r * 1.65,
            height=r * 1.65,
            fill_color=color,
            border_color=None,
        )
    elif shape == "triangle":
        _draw_polygon(pen, cx, cy, r, [(-0.9, -0.75), (0.9, -0.75), (0.0, 0.9)], color)
    elif shape == "diamond":
        _draw_polygon(
            pen,
            cx,
            cy,
            r,
            [(0.0, 0.98), (0.85, 0.0), (0.0, -0.98), (-0.85, 0.0)],
            color,
        )
    elif shape == "star":
        _draw_polygon(pen, cx, cy, r, _star_points(), color)
    elif shape == "cross":
        _draw_polygon(
            pen,
            cx,
            cy,
            r,
            [
                (-0.34, 0.9),
                (0.34, 0.9),
                (0.34, 0.34),
                (0.9, 0.34),
                (0.9, -0.34),
                (0.34, -0.34),
                (0.34, -0.9),
                (-0.34, -0.9),
                (-0.34, -0.34),
                (-0.9, -0.34),
                (-0.9, 0.34),
                (-0.34, 0.34),
            ],
            color,
        )
    elif shape == "hexagon":
        _draw_polygon(pen, cx, cy, r, _regular_polygon_points(6), color)
    elif shape == "pentagon":
        _draw_polygon(pen, cx, cy, r, _regular_polygon_points(5), color)
    elif shape == "ring":
        _draw_filled_circle(pen, cx, cy, r * 0.92, color)
        _draw_filled_circle(pen, cx, cy, r * 0.46, card_bg)
    elif shape == "target":
        _draw_filled_circle(pen, cx, cy, r * 0.94, color)
        _draw_filled_circle(pen, cx, cy, r * 0.60, card_bg)
        _draw_filled_circle(pen, cx, cy, r * 0.30, color)
    elif shape == "heart":
        _draw_filled_circle(pen, cx - 0.42 * r, cy + 0.25 * r, 0.48 * r, color)
        _draw_filled_circle(pen, cx + 0.42 * r, cy + 0.25 * r, 0.48 * r, color)
        _draw_polygon(pen, cx, cy, r, [(-0.88, 0.14), (0.88, 0.14), (0.0, -0.92)], color)
    elif shape == "moon":
        _draw_filled_circle(pen, cx, cy, r * 0.90, color)
        _draw_filled_circle(pen, cx + 0.38 * r, cy + 0.18 * r, r * 0.74, card_bg)
    elif shape == "arrow":
        _draw_polygon(
            pen,
            cx,
            cy,
            r,
            [
                (-0.34, -0.9),
                (0.34, -0.9),
                (0.34, 0.05),
                (0.86, 0.05),
                (0.0, 0.95),
                (-0.86, 0.05),
                (-0.34, 0.05),
            ],
            color,
        )
    elif shape == "house":
        _draw_polygon(
            pen,
            cx,
            cy,
            r,
            [
                (-0.72, -0.85),
                (0.72, -0.85),
                (0.72, 0.1),
                (0.95, 0.1),
                (0.0, 0.95),
                (-0.95, 0.1),
                (-0.72, 0.1),
            ],
            color,
        )
    elif shape == "sun":
        _draw_filled_circle(pen, cx, cy, r * 0.48, color)
        for i in range(8):
            angle = i * math.pi / 4
            x1 = cx + math.cos(angle) * r * 0.64
            y1 = cy + math.sin(angle) * r * 0.64
            x2 = cx + math.cos(angle) * r * 0.98
            y2 = cy + math.sin(angle) * r * 0.98
            draw_line(pen, x1, y1, x2, y2, color=color, width=max(2.0, card_size * 0.04))
    elif shape == "crown":
        _draw_polygon(
            pen,
            cx,
            cy,
            r,
            [
                (-0.88, -0.7),
                (0.88, -0.7),
                (0.95, 0.55),
                (0.45, -0.05),
                (0.0, 0.78),
                (-0.45, -0.05),
                (-0.95, 0.55),
            ],
            color,
        )
    elif shape == "hourglass":
        _draw_polygon(
            pen,
            cx,
            cy,
            r,
            [
                (-0.75, 0.85),
                (0.75, 0.85),
                (0.16, 0.0),
                (0.75, -0.85),
                (-0.75, -0.85),
                (-0.16, 0.0),
            ],
            color,
        )
    elif shape == "bowtie":
        _draw_polygon(
            pen,
            cx,
            cy,
            r,
            [
                (-0.9, 0.7),
                (-0.12, 0.14),
                (0.12, 0.14),
                (0.9, 0.7),
                (0.9, -0.7),
                (0.12, -0.14),
                (-0.12, -0.14),
                (-0.9, -0.7),
            ],
            color,
        )


# === Контроллер экрана игры «Найди пару» ===


class MemoryGame:
    """Экран и контроллер игры «Найди пару» с поддержкой таймера и рекордов."""

    def __init__(self, screen: turtle.Screen, on_exit_to_menu: Callable[[], None]) -> None:
        self.screen = screen
        self.on_exit_to_menu = on_exit_to_menu

        self.hud_pen = create_pen()
        self.board_pen = create_pen()

        self.hud = TopHUD(on_menu=self.on_exit_to_menu, on_restart=self.reset)
        self.grid_size = 4
        self.timed_mode = False
        self.board = self._build_grid(self.grid_size)

        self.deck: list[list[int]] = []
        self.revealed: list[list[bool]] = []
        self.matched: list[list[bool]] = []
        self.first_pick: tuple[int, int] | None = None
        self.moves = 0
        self.matched_pairs = 0
        self.total_pairs = 8
        self.streak = 0
        self.time_left = 0
        self.peek_used = False
        self.is_peeking = False
        self.is_game_over = False
        self.is_locked = False
        self.is_active = False
        self.result_modal: ResultModal | None = None
        self._session_id = 0

    def configure(self, grid_size: int = 4, timed_mode: bool = False) -> None:
        """Задаёт размер поля и режим таймера перед запуском игры."""
        self.grid_size = grid_size
        self.timed_mode = timed_mode

    def _build_grid(self, size: int) -> GridBoard:
        """Создаёт сетку GridBoard с подходящим масштабом под 4x4 или 6x6."""
        if size == 4:
            return GridBoard(rows=4, cols=4, center_x=0, center_y=-48, cell_size=96, gap=12)
        return GridBoard(rows=6, cols=6, center_x=0, center_y=-48, cell_size=66, gap=8)

    def _update_mode_buttons(self) -> None:
        """Обновляет кнопки переключения сложности и режима времени в HUD."""
        btn_4x4 = Button(
            label="4×4",
            x=122,
            y=288,
            width=56,
            height=36,
            callback=lambda: self.set_difficulty(4),
            variant=(
                ButtonVariant.TOGGLE_ACTIVE
                if self.grid_size == 4
                else ButtonVariant.SECONDARY
            ),
            font_size=11,
        )
        btn_6x6 = Button(
            label="6×6",
            x=184,
            y=288,
            width=56,
            height=36,
            callback=lambda: self.set_difficulty(6),
            variant=(
                ButtonVariant.TOGGLE_ACTIVE
                if self.grid_size == 6
                else ButtonVariant.SECONDARY
            ),
            font_size=11,
        )
        btn_timer = Button(
            label="На время: ВКЛ" if self.timed_mode else "На время: ВЫКЛ",
            x=302,
            y=288,
            width=156,
            height=36,
            callback=self.toggle_timed_mode,
            variant=(
                ButtonVariant.TOGGLE_ACTIVE
                if self.timed_mode
                else ButtonVariant.SECONDARY
            ),
            font_size=11,
        )
        self.hud.set_extra_buttons([btn_4x4, btn_6x6, btn_timer])

    def start(self) -> None:
        """Активирует экран игры и назначает обработчик кликов."""
        self.is_active = True
        self.screen.onscreenclick(self.handle_click)
        self.reset()

    def cleanup(self) -> None:
        """Отключает обработчики и очищает все черепахи игры."""
        self.is_active = False
        self._session_id += 1
        self.result_modal = None
        self.screen.onscreenclick(None)
        reset_pen(self.hud_pen)
        reset_pen(self.board_pen)
        self.screen.update()

    def set_difficulty(self, size: int) -> None:
        """Переключает сложность игры (4x4 или 6x6) и запускает новую партию."""
        if size == self.grid_size:
            return
        self.grid_size = size
        self.reset()

    def toggle_timed_mode(self) -> None:
        """Переключает режим игры на время и запускает новую партию."""
        self.timed_mode = not self.timed_mode
        self.reset()

    def reset(self) -> None:
        """Сбрасывает состояние партии и перерисовывает экран."""
        if not self.is_active:
            return

        self._session_id += 1
        self.board = self._build_grid(self.grid_size)
        self.deck = create_deck(self.grid_size, self.grid_size)
        self.revealed = [[False] * self.grid_size for _ in range(self.grid_size)]
        self.matched = [[False] * self.grid_size for _ in range(self.grid_size)]
        self.first_pick = None
        self.moves = 0
        self.matched_pairs = 0
        self.total_pairs = (self.grid_size * self.grid_size) // 2
        self.streak = 0
        self.time_left = TIME_LIMITS[self.grid_size] if self.timed_mode else 0
        self.peek_used = False
        self.is_peeking = False
        self.is_game_over = False
        self.is_locked = False
        self.result_modal = None

        self._update_mode_buttons()
        self.hud.set_status("Найдите все пары карточек", TEXT_COLOR)
        self._refresh_counter()
        self._redraw_all()

        if self.timed_mode:
            self._schedule_timer_tick()

    def trigger_secret_peek(self) -> None:
        """Пасхалка по клавише P: один раз за партию ненадолго открывает все карточки."""
        if (
            not self.is_active
            or self.is_game_over
            or self.is_locked
            or self.peek_used
            or self.first_pick is not None
        ):
            return

        self.peek_used = True
        self.is_peeking = True
        self.is_locked = True
        self.hud.set_status("Секретная подсказка! Запомните фигуры!", GOLD_COLOR)
        self._redraw_all()

        token = self._session_id
        self.screen.ontimer(lambda t=token: self._end_secret_peek(t), PEEK_DELAY_MS)

    def _end_secret_peek(self, token: int) -> None:
        """Скрывает карточки после секретного просмотра."""
        if not self.is_active or token != self._session_id or self.is_game_over:
            return

        self.is_peeking = False
        self.is_locked = False
        self.hud.set_status("Выберите две карточки", TEXT_COLOR)
        self._redraw_all()

    def _schedule_timer_tick(self) -> None:
        """Планирует следующий секундный тик таймера."""
        token = self._session_id
        self.screen.ontimer(lambda t=token: self._on_timer_tick(t), 1000)

    def _on_timer_tick(self, token: int) -> None:
        """Обновляет обратный отсчёт в режиме «На время» без блокировки интерфейса."""
        if not self.is_active or token != self._session_id or self.is_game_over:
            return

        self.time_left -= 1
        if is_time_expired(self.time_left):
            self.time_left = 0
            self.is_game_over = True
            self.is_locked = True
            self.hud.set_status("Время вышло!", DANGER_COLOR)
            self._refresh_counter()
            self.result_modal = ResultModal(
                title="Время вышло!",
                subtitle=(
                    f"Найдено пар: {self.matched_pairs} из {self.total_pairs}"
                    f"  |  Ходы: {self.moves}"
                ),
                on_restart=self.reset,
                on_menu=self.on_exit_to_menu,
                accent_color=DANGER_COLOR,
            )
            self._redraw_all()
            return

        self._refresh_counter()
        self.hud.draw(self.hud_pen)
        self.screen.update()
        self._schedule_timer_tick()

    def _refresh_counter(self) -> None:
        """Обновляет текст счётчика ходов, найденных пар и таймера."""
        base = f"Ходы: {self.moves}   |   Пары: {self.matched_pairs} / {self.total_pairs}"
        if self.timed_mode:
            self.hud.set_counter(f"{base}   |   Время: {self.time_left} с")
        else:
            self.hud.set_counter(base)

    def _redraw_all(self) -> None:
        """Перерисовывает HUD, игровое поле и модальное окно (если открыто)."""
        self.hud.draw(self.hud_pen)
        self._draw_board()
        if self.result_modal is not None:
            self.result_modal.draw(self.board_pen)
        self.screen.update()

    def _draw_board(self) -> None:
        """Отрисовывает все карточки поля на основе текущего состояния."""
        reset_pen(self.board_pen)
        question_size = 20 if self.grid_size == 4 else 14

        for row in range(self.grid_size):
            for col in range(self.grid_size):
                is_matched = self.matched[row][col]
                is_open = self.revealed[row][col] or self.is_peeking
                cx, cy = self.board.cell_center(row, col)

                if is_matched:
                    card_bg = SUCCESS_SOFT_COLOR
                    self.board.draw_cell(
                        self.board_pen,
                        row,
                        col,
                        fill_color=card_bg,
                        border_color=SUCCESS_COLOR,
                        border_width=2.0,
                    )
                    draw_card_symbol(
                        self.board_pen,
                        self.deck[row][col],
                        cx,
                        cy,
                        self.board.cell_size,
                        card_bg,
                    )
                elif is_open:
                    card_bg = SURFACE_COLOR
                    self.board.draw_cell(
                        self.board_pen,
                        row,
                        col,
                        fill_color=card_bg,
                        border_color=ACCENT_COLOR,
                        border_width=2.5,
                    )
                    draw_card_symbol(
                        self.board_pen,
                        self.deck[row][col],
                        cx,
                        cy,
                        self.board.cell_size,
                        card_bg,
                    )
                else:
                    self.board.draw_cell(
                        self.board_pen,
                        row,
                        col,
                        fill_color=ACCENT_SOFT_COLOR,
                        border_color=ACCENT_SOFT_BORDER,
                        border_width=1.5,
                    )
                    draw_text(
                        self.board_pen,
                        x=cx,
                        y=cy,
                        text="?",
                        color=ACCENT_COLOR,
                        size=question_size,
                        weight="bold",
                        align="center",
                        v_center=True,
                    )

    def _show_win_modal(self, token: int) -> None:
        """Показывает окно оповещения о победе с рекордом и кнопками «Заново» и «Меню»."""
        if not self.is_active or token != self._session_id:
            return

        subtitle = f"Все {self.total_pairs} пар найдены за {self.moves} ходов"
        if self.timed_mode:
            subtitle = f"{subtitle} (осталось {self.time_left} с)"

        badges: list[str] = []
        if not self.peek_used:
            is_new_record, best_moves = update_memory_record(
                self.grid_size,
                self.timed_mode,
                self.moves,
            )
            if is_new_record:
                badges.append(f"Новый рекорд: {best_moves} ходов!")
            else:
                badges.append(f"Лучший результат: {best_moves} ходов")

        if self.moves <= FAST_WIN_THRESHOLD[self.grid_size] and not self.peek_used:
            badges.append("Пасхалка: Молниеносная память!")

        self.result_modal = ResultModal(
            title="Победа!",
            subtitle=subtitle,
            on_restart=self.reset,
            on_menu=self.on_exit_to_menu,
            accent_color=SUCCESS_COLOR,
            badge_text="  •  ".join(badges),
        )
        self._redraw_all()

    def handle_click(self, x: float, y: float) -> None:
        """Обрабатывает клики по окну победы, верхней панели и игровому полю."""
        if not self.is_active:
            return

        if self.result_modal is not None and self.result_modal.handle_click(x, y):
            return

        if self.hud.handle_click(x, y):
            return

        if self.is_game_over or self.is_locked:
            return

        cell = self.board.coords_to_cell(x, y)
        if cell is None:
            return

        row, col = cell
        if self.revealed[row][col] or self.matched[row][col]:
            return

        self.revealed[row][col] = True

        if self.first_pick is None:
            self.first_pick = (row, col)
            self._draw_board()
            self.screen.update()
            return

        first = self.first_pick
        second = (row, col)
        self.first_pick = None
        self.moves += 1

        if is_pair_match(self.deck, first, second):
            self.matched[first[0]][first[1]] = True
            self.matched[second[0]][second[1]] = True
            self.matched_pairs += 1
            self.streak += 1

            # В режиме на время за серию от 2 совпадений подряд начисляем бонусные секунды
            if self.timed_mode and self.streak >= 2 and not is_memory_won(
                self.matched_pairs, self.total_pairs
            ):
                self.time_left += COMBO_TIME_BONUS
                status = f"Серия x{self.streak}! +{COMBO_TIME_BONUS} с"
            elif self.streak >= 2:
                status = f"Отлично! Серия: {self.streak} подряд!"
            else:
                status = "Отлично! Пара совпала"

            self._refresh_counter()

            if is_memory_won(self.matched_pairs, self.total_pairs):
                self.is_game_over = True
                self.is_locked = True
                self.hud.set_status("Победа! Все пары найдены!", SUCCESS_COLOR)
                self._redraw_all()
                token = self._session_id
                self.screen.ontimer(lambda t=token: self._show_win_modal(t), 380)
                return

            self.hud.set_status(status, ACCENT_COLOR)
            self._redraw_all()
        else:
            self.streak = 0
            self.is_locked = True
            self.hud.set_status("Не совпали — запомните карточки", MUTED_TEXT_COLOR)
            self._refresh_counter()
            self._redraw_all()

            token = self._session_id
            self.screen.ontimer(
                lambda t=token, p1=first, p2=second: self._hide_mismatch(t, p1, p2),
                MISMATCH_DELAY_MS,
            )

    def _hide_mismatch(
        self,
        token: int,
        first: tuple[int, int],
        second: tuple[int, int],
    ) -> None:
        """Закрывает две несовпавшие карточки после паузы без блокировки UI."""
        if not self.is_active or token != self._session_id or self.is_game_over:
            return

        self.revealed[first[0]][first[1]] = False
        self.revealed[second[0]][second[1]] = False
        self.is_locked = False
        self.hud.set_status("Выберите две карточки", TEXT_COLOR)
        self._redraw_all()

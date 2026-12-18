"""Игра «Крестики-нолики» 3x3 с выбором стороны, ботом Минимакс и счётом."""

from __future__ import annotations

import math
import random
import turtle
from typing import Callable

from ui import (
    ACCENT_COLOR,
    BORDER_COLOR,
    DANGER_COLOR,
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
    reset_pen,
)


# === Константы игры ===

X_COLOR = "#2563EB"
O_COLOR = "#EF4444"
BOT_THINK_DELAY_MS = 280
RESULT_MODAL_DELAY_MS = 520

WIN_LINES: tuple[tuple[tuple[int, int], tuple[int, int], tuple[int, int]], ...] = (
    # Строки
    ((0, 0), (0, 1), (0, 2)),
    ((1, 0), (1, 1), (1, 2)),
    ((2, 0), (2, 1), (2, 2)),
    # Столбцы
    ((0, 0), (1, 0), (2, 0)),
    ((0, 1), (1, 1), (2, 1)),
    ((0, 2), (1, 2), (2, 2)),
    # Диагонали
    ((0, 0), (1, 1), (2, 2)),
    ((0, 2), (1, 1), (2, 0)),
)


# === Чистая игровая логика и ИИ (отделены от отрисовки) ===


def create_empty_board() -> list[list[str]]:
    """Создаёт пустое игровое поле 3x3."""
    return [["" for _ in range(3)] for _ in range(3)]


def check_winner(
    board: list[list[str]],
) -> tuple[str | None, tuple[tuple[int, int], tuple[int, int], tuple[int, int]] | None]:
    """Проверяет наличие победителя. Возвращает (символ, линия) или (None, None)."""
    for line in WIN_LINES:
        (r1, c1), (r2, c2), (r3, c3) = line
        symbol = board[r1][c1]
        if symbol and symbol == board[r2][c2] == board[r3][c3]:
            return symbol, line
    return None, None


def is_board_full(board: list[list[str]]) -> bool:
    """Возвращает True, если на поле не осталось свободных клеток."""
    return all(cell != "" for row in board for cell in row)


def is_draw(board: list[list[str]]) -> bool:
    """Возвращает True при ничьей (поле заполнено, но победителя нет)."""
    winner, _ = check_winner(board)
    return winner is None and is_board_full(board)


def get_empty_cells(board: list[list[str]]) -> list[tuple[int, int]]:
    """Возвращает список координат всех свободных клеток (row, col)."""
    return [(r, c) for r in range(3) for c in range(3) if board[r][c] == ""]


def _minimax(
    board: list[list[str]],
    depth: int,
    is_maximizing: bool,
    bot_symbol: str,
    player_symbol: str,
) -> int:
    """Рекурсивный алгоритм Минимакс для оценки оптимальности позиции."""
    winner, _ = check_winner(board)
    if winner == bot_symbol:
        return 10 - depth
    if winner == player_symbol:
        return depth - 10
    if is_board_full(board):
        return 0

    empty_cells = get_empty_cells(board)
    if is_maximizing:
        best_score = -100
        for r, c in empty_cells:
            board[r][c] = bot_symbol
            score = _minimax(board, depth + 1, False, bot_symbol, player_symbol)
            board[r][c] = ""
            if score > best_score:
                best_score = score
        return best_score

    best_score = 100
    for r, c in empty_cells:
        board[r][c] = player_symbol
        score = _minimax(board, depth + 1, True, bot_symbol, player_symbol)
        board[r][c] = ""
        if score < best_score:
            best_score = score
    return best_score


def choose_minimax_move(
    board: list[list[str]],
    bot_symbol: str = "O",
    player_symbol: str = "X",
) -> tuple[int, int] | None:
    """Выбирает оптимальный ход для непобедимого бота с помощью Минимакс."""
    empty_cells = get_empty_cells(board)
    if not empty_cells:
        return None

    # На пустом поле центр или угол всегда оптимальны и ускоряют первый ход
    if len(empty_cells) == 9:
        return random.choice([(1, 1), (0, 0), (0, 2), (2, 0), (2, 2)])

    best_score = -100
    best_moves: list[tuple[int, int]] = []

    for r, c in empty_cells:
        board[r][c] = bot_symbol
        score = _minimax(board, 0, False, bot_symbol, player_symbol)
        board[r][c] = ""
        if score > best_score:
            best_score = score
            best_moves = [(r, c)]
        elif score == best_score:
            best_moves.append((r, c))

    return random.choice(best_moves)


def choose_bot_move(
    board: list[list[str]],
    bot_symbol: str = "O",
    player_symbol: str = "X",
    difficulty: str = "easy",
) -> tuple[int, int] | None:
    """Выбирает ход для бота в зависимости от уровня сложности ('easy' или 'hard')."""
    if difficulty == "hard":
        return choose_minimax_move(board, bot_symbol, player_symbol)

    empty_cells = get_empty_cells(board)
    if not empty_cells:
        return None

    # 1. Ищем немедленный выигрышный ход для бота
    for r, c in empty_cells:
        board[r][c] = bot_symbol
        winner, _ = check_winner(board)
        board[r][c] = ""
        if winner == bot_symbol:
            return r, c

    # 2. Блокируем выигрышный ход игрока
    for r, c in empty_cells:
        board[r][c] = player_symbol
        winner, _ = check_winner(board)
        board[r][c] = ""
        if winner == player_symbol:
            return r, c

    # 3. Занимаем центр, если он свободен
    if board[1][1] == "":
        return 1, 1

    # 4. Занимаем случайный свободный угол
    corners = [(r, c) for r, c in ((0, 0), (0, 2), (2, 0), (2, 2)) if board[r][c] == ""]
    if corners:
        return random.choice(corners)

    # 5. Иначе выбираем любую свободную клетку
    return random.choice(empty_cells)


# === Отрисовка символов X и O ===


def draw_x(pen: turtle.Turtle, cx: float, cy: float, cell_size: float) -> None:
    """Рисует минималистичный крестик X в центре клетки."""
    offset = cell_size * 0.27
    draw_line(pen, cx - offset, cy + offset, cx + offset, cy - offset, color=X_COLOR, width=8)
    draw_line(pen, cx - offset, cy - offset, cx + offset, cy + offset, color=X_COLOR, width=8)


def draw_o(pen: turtle.Turtle, cx: float, cy: float, cell_size: float) -> None:
    """Рисует минималистичный нолик O в центре клетки."""
    radius = cell_size * 0.28
    pen.penup()
    pen.setheading(0)
    pen.pencolor(O_COLOR)
    pen.pensize(8)
    pen.goto(cx, cy - radius)
    pen.pendown()
    pen.circle(radius)
    pen.penup()


# === Контроллер экрана игры «Крестики-нолики» ===


class TicTacToeGame:
    """Экран и контроллер игры «Крестики-нолики» с выбором стороны и тремя режимами."""

    def __init__(self, screen: turtle.Screen, on_exit_to_menu: Callable[[], None]) -> None:
        self.screen = screen
        self.on_exit_to_menu = on_exit_to_menu

        self.hud_pen = create_pen()
        self.board_pen = create_pen()

        self.hud = TopHUD(on_menu=self.on_exit_to_menu, on_restart=self.reset)
        self.board = GridBoard(rows=3, cols=3, center_x=0, center_y=-48, cell_size=126, gap=10)

        self.mode = "pvp"  # "pvp", "bot_easy", "bot_hard"
        self.player_symbol = "X"
        self.bot_symbol = "O"

        self.cells: list[list[str]] = create_empty_board()
        self.current_player = "X"
        self.moves = 0
        self.winner: str | None = None
        self.winning_line: tuple[tuple[int, int], tuple[int, int], tuple[int, int]] | None = None
        self.scores = {"X": 0, "O": 0, "player": 0, "bot": 0, "draw": 0}
        self.is_game_over = False
        self.is_locked = False
        self.is_active = False
        self.result_modal: ResultModal | None = None
        self._session_id = 0

    def configure(self, mode: str = "pvp", player_symbol: str = "X") -> None:
        """Задаёт режим игры, сторону игрока и сбрасывает счёт серии."""
        self.mode = mode
        self.player_symbol = player_symbol if player_symbol in ("X", "O") else "X"
        self.bot_symbol = "O" if self.player_symbol == "X" else "X"
        self._reset_scores()

    def _reset_scores(self) -> None:
        """Обнуляет счёт текущей серии раундов."""
        self.scores = {"X": 0, "O": 0, "player": 0, "bot": 0, "draw": 0}

    def _is_bot_mode(self) -> bool:
        """Возвращает True, если выбран режим игры против бота."""
        return self.mode in ("bot_easy", "bot_hard")

    def _update_mode_buttons(self) -> None:
        """Обновляет кнопки переключения режима и стороны в верхней панели."""
        buttons: list[Button] = []
        if self._is_bot_mode():
            buttons.append(
                Button(
                    label=f"Вы: {self.player_symbol}",
                    x=-76,
                    y=288,
                    width=112,
                    height=36,
                    callback=self.toggle_player_side,
                    variant=ButtonVariant.TOGGLE_ACTIVE,
                    font_size=10,
                )
            )

        buttons.extend(
            [
                Button(
                    label="2 игрока",
                    x=96,
                    y=288,
                    width=92,
                    height=36,
                    callback=lambda: self.set_mode("pvp"),
                    variant=(
                        ButtonVariant.TOGGLE_ACTIVE
                        if self.mode == "pvp"
                        else ButtonVariant.SECONDARY
                    ),
                    font_size=10,
                ),
                Button(
                    label="Бот (Лёгкий)",
                    x=206,
                    y=288,
                    width=112,
                    height=36,
                    callback=lambda: self.set_mode("bot_easy"),
                    variant=(
                        ButtonVariant.TOGGLE_ACTIVE
                        if self.mode == "bot_easy"
                        else ButtonVariant.SECONDARY
                    ),
                    font_size=10,
                ),
                Button(
                    label="Бот (Умный)",
                    x=326,
                    y=288,
                    width=112,
                    height=36,
                    callback=lambda: self.set_mode("bot_hard"),
                    variant=(
                        ButtonVariant.TOGGLE_ACTIVE
                        if self.mode == "bot_hard"
                        else ButtonVariant.SECONDARY
                    ),
                    font_size=10,
                ),
            ]
        )
        self.hud.set_extra_buttons(buttons)

    def start(self) -> None:
        """Активирует экран игры и назначает обработчик кликов."""
        self.is_active = True
        self.screen.onscreenclick(self.handle_click)
        self.reset()

    def cleanup(self) -> None:
        """Отключает обработчики и очищает черепах игры."""
        self.is_active = False
        self._session_id += 1
        self.result_modal = None
        self.screen.onscreenclick(None)
        reset_pen(self.hud_pen)
        reset_pen(self.board_pen)
        self.screen.update()

    def set_mode(self, mode: str) -> None:
        """Переключает режим игры, сбрасывает счёт серии и начинает новую партию."""
        if mode == self.mode:
            return
        self.mode = mode
        self._reset_scores()
        self.reset()

    def toggle_player_side(self) -> None:
        """Меняет сторону игрока (X или O) в режиме против бота и перезапускает раунд."""
        if not self._is_bot_mode():
            return
        self.player_symbol = "O" if self.player_symbol == "X" else "X"
        self.bot_symbol = "O" if self.player_symbol == "X" else "X"
        self.reset()

    def reset(self) -> None:
        """Сбрасывает доску для новой партии; если бот играет за X, запускает его ход."""
        if not self.is_active:
            return

        self._session_id += 1
        self.cells = create_empty_board()
        self.current_player = "X"
        self.moves = 0
        self.winner = None
        self.winning_line = None
        self.is_game_over = False
        self.result_modal = None

        bot_starts = self._is_bot_mode() and self.bot_symbol == "X"
        self.is_locked = bot_starts

        self._update_mode_buttons()
        self._update_hud_text()
        self._redraw_all()

        if bot_starts:
            token = self._session_id
            self.screen.ontimer(
                lambda t=token: self._perform_bot_move(t),
                BOT_THINK_DELAY_MS,
            )

    def _update_hud_text(self) -> None:
        """Обновляет статус и счётчик ходов/счёта в верхней панели."""
        if self._is_bot_mode():
            score_text = (
                f"Ходов: {self.moves}   |   "
                f"Игрок - {self.scores['player']}, "
                f"Бот - {self.scores['bot']}, "
                f"Ничья - {self.scores['draw']}"
            )
        else:
            score_text = (
                f"Ходов: {self.moves}   |   "
                f"Игрок X - {self.scores['X']}, "
                f"Игрок O - {self.scores['O']}, "
                f"Ничья - {self.scores['draw']}"
            )
        self.hud.set_counter(score_text)

        if self.winner is not None:
            if self._is_bot_mode() and self.winner == self.bot_symbol:
                self.hud.set_status(f"Победил бот ({self.bot_symbol})!", DANGER_COLOR)
            elif self._is_bot_mode() and self.winner == self.player_symbol:
                self.hud.set_status(f"Вы победили ({self.player_symbol})!", SUCCESS_COLOR)
            else:
                self.hud.set_status(f"Победа: игрок {self.winner}!", SUCCESS_COLOR)
        elif self.is_game_over:
            self.hud.set_status("Ничья! Поле заполнено", MUTED_TEXT_COLOR)
        else:
            if self._is_bot_mode() and self.current_player == self.bot_symbol:
                self.hud.set_status(f"Ход бота ({self.bot_symbol})...", ACCENT_COLOR)
            elif self._is_bot_mode():
                self.hud.set_status(f"Ваш ход ({self.player_symbol})", TEXT_COLOR)
            else:
                self.hud.set_status(f"Сейчас ходит: {self.current_player}", TEXT_COLOR)

    def _redraw_all(self) -> None:
        """Перерисовывает верхнюю панель, игровое поле и окно результата."""
        self.hud.draw(self.hud_pen)
        self._draw_board()
        if self.result_modal is not None:
            self.result_modal.draw(self.board_pen)
        self.screen.update()

    def _draw_board(self) -> None:
        """Отрисовывает поле 3x3, фигуры X/O и подсветку выигрышной линии."""
        reset_pen(self.board_pen)
        win_cells = set(self.winning_line) if self.winning_line else set()

        for row in range(3):
            for col in range(3):
                is_win_cell = (row, col) in win_cells
                fill_color = SUCCESS_SOFT_COLOR if is_win_cell else SURFACE_COLOR
                border_color = SUCCESS_COLOR if is_win_cell else BORDER_COLOR
                border_width = 2.5 if is_win_cell else 1.5

                self.board.draw_cell(
                    self.board_pen,
                    row,
                    col,
                    fill_color=fill_color,
                    border_color=border_color,
                    border_width=border_width,
                )

                cx, cy = self.board.cell_center(row, col)
                symbol = self.cells[row][col]
                if symbol == "X":
                    draw_x(self.board_pen, cx, cy, self.board.cell_size)
                elif symbol == "O":
                    draw_o(self.board_pen, cx, cy, self.board.cell_size)

        if self.winning_line is not None:
            self._draw_winning_strike(self.winning_line)

    def _draw_winning_strike(
        self,
        line: tuple[tuple[int, int], tuple[int, int], tuple[int, int]],
    ) -> None:
        """Рисует линию поверх выигрышной комбинации из трёх клеток."""
        x1, y1 = self.board.cell_center(*line[0])
        x2, y2 = self.board.cell_center(*line[2])

        dx = x2 - x1
        dy = y2 - y1
        length = math.hypot(dx, dy)
        if length == 0:
            return

        extend = self.board.cell_size * 0.24
        ux = dx / length
        uy = dy / length

        draw_line(
            self.board_pen,
            x1 - ux * extend,
            y1 - uy * extend,
            x2 + ux * extend,
            y2 + uy * extend,
            color=SUCCESS_COLOR,
            width=6,
        )

    def _show_result_modal(self, token: int) -> None:
        """Показывает оповещение о победе или ничьей с кнопками «Заново» и «Меню»."""
        if not self.is_active or token != self._session_id:
            return

        badge_text = ""
        if self.winner is not None:
            if self._is_bot_mode() and self.winner == self.bot_symbol:
                title = "Победил бот!"
                accent = DANGER_COLOR
            elif self._is_bot_mode() and self.winner == self.player_symbol:
                title = "Вы победили!"
                accent = SUCCESS_COLOR
            else:
                title = f"Победил игрок {self.winner}!"
                accent = SUCCESS_COLOR
            subtitle = f"Партия завершена за {self.moves} ходов"
        else:
            title = "Ничья!"
            accent = ACCENT_COLOR
            subtitle = f"Поле полностью заполнено за {self.moves} ходов"

        if self._is_bot_mode():
            badge_text = f"Счёт: Игрок - {self.scores['player']}, Бот - {self.scores['bot']}"

        self.result_modal = ResultModal(
            title=title,
            subtitle=subtitle,
            on_restart=self.reset,
            on_menu=self.on_exit_to_menu,
            accent_color=accent,
            badge_text=badge_text,
        )
        self._redraw_all()

    def _apply_move(self, row: int, col: int, symbol: str) -> None:
        """Выполняет ход, обновляет счёт и проверяет завершение партии."""
        self.cells[row][col] = symbol
        self.moves += 1

        winner, win_line = check_winner(self.cells)
        if winner is not None:
            self.winner = winner
            self.winning_line = win_line
            if self._is_bot_mode():
                if winner == self.player_symbol:
                    self.scores["player"] += 1
                else:
                    self.scores["bot"] += 1
            else:
                self.scores[winner] += 1
            self.is_game_over = True
            self.is_locked = True
        elif is_draw(self.cells):
            self.scores["draw"] += 1
            self.is_game_over = True
            self.is_locked = True
        else:
            self.current_player = "O" if symbol == "X" else "X"

        self._update_hud_text()
        self._redraw_all()

        if self.is_game_over:
            token = self._session_id
            self.screen.ontimer(
                lambda t=token: self._show_result_modal(t),
                RESULT_MODAL_DELAY_MS,
            )

    def handle_click(self, x: float, y: float) -> None:
        """Обрабатывает клик по окну итога, HUD или игровому полю 3x3."""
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
        if self.cells[row][col] != "":
            return

        self._apply_move(row, col, self.current_player)

        if (
            self._is_bot_mode()
            and not self.is_game_over
            and self.current_player == self.bot_symbol
        ):
            self.is_locked = True
            token = self._session_id
            self.screen.ontimer(
                lambda t=token: self._perform_bot_move(t),
                BOT_THINK_DELAY_MS,
            )

    def _perform_bot_move(self, token: int) -> None:
        """Выполняет ответный ход бота по таймеру без зависания интерфейса."""
        if not self.is_active or token != self._session_id or self.is_game_over:
            return

        difficulty = "hard" if self.mode == "bot_hard" else "easy"
        move = choose_bot_move(
            self.cells,
            bot_symbol=self.bot_symbol,
            player_symbol=self.player_symbol,
            difficulty=difficulty,
        )
        self.is_locked = False
        if move is not None:
            row, col = move
            self._apply_move(row, col, self.bot_symbol)

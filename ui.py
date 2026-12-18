"""Базовые элементы интерфейса, сетка GridBoard и хранение рекордов."""

from __future__ import annotations

from enum import Enum
import json
from pathlib import Path
import turtle
from typing import Any, Callable


# === Константы окна и минималистичной цветовой палитры ===

WINDOW_WIDTH = 800
WINDOW_HEIGHT = 650

BG_COLOR = "#F7F9FC"
SURFACE_COLOR = "#FFFFFF"
BORDER_COLOR = "#CBD5E1"
DIVIDER_COLOR = "#E2E8F0"
TEXT_COLOR = "#1F2937"
MUTED_TEXT_COLOR = "#64748B"

ACCENT_COLOR = "#2563EB"
ACCENT_TEXT_COLOR = "#FFFFFF"
ACCENT_SOFT_COLOR = "#EFF6FF"
ACCENT_SOFT_BORDER = "#93C5FD"

SUCCESS_COLOR = "#10B981"
SUCCESS_SOFT_COLOR = "#ECFDF5"
DANGER_COLOR = "#EF4444"
DANGER_SOFT_COLOR = "#FEF2F2"
GOLD_COLOR = "#D97706"

FONT_FAMILY = "Segoe UI"
RECORDS_PATH = Path(__file__).resolve().parent / "records.json"


class ButtonVariant(str, Enum):
    """Варианты визуального оформления прямоугольных кнопок."""

    PRIMARY = "primary"
    SECONDARY = "secondary"
    TOGGLE_ACTIVE = "toggle_active"


# === Хранение рекордов и статистики (pathlib + json) ===


def _default_records() -> dict[str, Any]:
    """Возвращает структуру рекордов по умолчанию."""
    return {
        "memory_best_moves": {},
        "tictactoe_stats": {
            "pvp_x": 0,
            "pvp_o": 0,
            "pvp_draws": 0,
            "bot_wins": 0,
            "bot_losses": 0,
            "bot_draws": 0,
        },
    }


def load_records(path: Path | None = None) -> dict[str, Any]:
    """Безопасно загружает рекорды и статистику из JSON-файла."""
    target = RECORDS_PATH if path is None else path
    defaults = _default_records()
    if not target.exists():
        return defaults

    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return defaults
        best_moves = raw.get("memory_best_moves", {})
        ttt_stats = raw.get("tictactoe_stats", {})
        if isinstance(best_moves, dict):
            defaults["memory_best_moves"] = best_moves
        if isinstance(ttt_stats, dict):
            defaults["tictactoe_stats"].update(ttt_stats)
    except (OSError, json.JSONDecodeError, TypeError):
        return _default_records()

    return defaults


def save_records(data: dict[str, Any], path: Path | None = None) -> None:
    """Безопасно сохраняет рекорды и статистику в JSON-файл."""
    target = RECORDS_PATH if path is None else path
    try:
        target.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass


def update_memory_record(
    grid_size: int,
    timed_mode: bool,
    moves: int,
    path: Path | None = None,
) -> tuple[bool, int]:
    """Обновляет лучший результат (минимум ходов) в игре «Найди пару».

    Возвращает кортеж (установлен_ли_новый_рекорд, лучшее_число_ходов).
    """
    records = load_records(path)
    mode_key = f"{grid_size}x{grid_size}_{'timed' if timed_mode else 'free'}"
    best_map = records["memory_best_moves"]
    previous_best = best_map.get(mode_key)

    if previous_best is None or moves < int(previous_best):
        best_map[mode_key] = moves
        save_records(records, path)
        return True, moves

    return False, int(previous_best)


def get_memory_record(
    grid_size: int,
    timed_mode: bool,
    path: Path | None = None,
) -> int | None:
    """Возвращает сохранённый рекорд ходов для указанного режима «Найди пару»."""
    records = load_records(path)
    mode_key = f"{grid_size}x{grid_size}_{'timed' if timed_mode else 'free'}"
    value = records["memory_best_moves"].get(mode_key)
    return int(value) if value is not None else None


# === Вспомогательные функции отрисовки (turtle) ===


def create_pen() -> turtle.Turtle:
    """Создаёт скрытую черепаху для мгновенной отрисовки без анимации."""
    pen = turtle.Turtle(visible=False)
    pen.speed(0)
    pen.penup()
    return pen


def reset_pen(pen: turtle.Turtle) -> None:
    """Очищает рисунки черепахи, сбрасывает угол и прячет курсор."""
    pen.clear()
    pen.hideturtle()
    pen.penup()
    pen.setheading(0)


def draw_rect(
    pen: turtle.Turtle,
    center_x: float,
    center_y: float,
    width: float,
    height: float,
    fill_color: str | None = None,
    border_color: str | None = None,
    border_width: float = 1.5,
) -> None:
    """Рисует чёткий прямоугольник без скругления углов с центром в (center_x, center_y)."""
    left = center_x - width / 2
    bottom = center_y - height / 2

    pen.penup()
    pen.setheading(0)
    pen.pensize(border_width)

    if border_color is not None:
        pen.pencolor(border_color)
    elif fill_color is not None:
        pen.pencolor(fill_color)

    if fill_color is not None:
        pen.fillcolor(fill_color)

    pen.goto(left, bottom)
    if border_color is not None or fill_color is not None:
        pen.pendown()

    if fill_color is not None:
        pen.begin_fill()

    for _ in range(2):
        pen.forward(width)
        pen.left(90)
        pen.forward(height)
        pen.left(90)

    if fill_color is not None:
        pen.end_fill()

    pen.penup()
    pen.setheading(0)


def draw_line(
    pen: turtle.Turtle,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str = BORDER_COLOR,
    width: float = 1.5,
) -> None:
    """Рисует прямой отрезок между точками (x1, y1) и (x2, y2)."""
    pen.penup()
    pen.pencolor(color)
    pen.pensize(width)
    pen.goto(x1, y1)
    pen.pendown()
    pen.goto(x2, y2)
    pen.penup()


def draw_text(
    pen: turtle.Turtle,
    x: float,
    y: float,
    text: str,
    color: str = TEXT_COLOR,
    size: int = 14,
    weight: str = "normal",
    align: str = "center",
    v_center: bool = False,
) -> None:
    """Выводит текст на холст; при v_center=True центрирует его по вертикали."""
    pen.penup()
    pen.pencolor(color)
    draw_y = y - size * 0.72 if v_center else y
    pen.goto(x, draw_y)
    pen.write(text, align=align, font=(FONT_FAMILY, size, weight))


# === Компоненты пользовательского интерфейса ===


class Button:
    """Минималистичная прямоугольная кнопка без скругления углов."""

    def __init__(
        self,
        label: str,
        x: float,
        y: float,
        width: float,
        height: float,
        callback: Callable[[], None],
        variant: str | ButtonVariant = ButtonVariant.SECONDARY,
        font_size: int = 12,
    ) -> None:
        self.label = label
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.callback = callback
        self.variant = ButtonVariant(variant)
        self.font_size = font_size

    def contains(self, click_x: float, click_y: float) -> bool:
        """Возвращает True, если координаты клика находятся внутри кнопки."""
        half_w = self.width / 2
        half_h = self.height / 2
        return (
            self.x - half_w <= click_x <= self.x + half_w
            and self.y - half_h <= click_y <= self.y + half_h
        )

    def draw(self, pen: turtle.Turtle) -> None:
        """Отрисовывает кнопку в зависимости от её варианта оформления."""
        if self.variant == ButtonVariant.PRIMARY:
            fill_color = ACCENT_COLOR
            border_color = ACCENT_COLOR
            text_color = ACCENT_TEXT_COLOR
            weight = "bold"
            border_width = 1.5
        elif self.variant == ButtonVariant.TOGGLE_ACTIVE:
            fill_color = ACCENT_SOFT_COLOR
            border_color = ACCENT_COLOR
            text_color = ACCENT_COLOR
            weight = "bold"
            border_width = 2.0
        else:
            fill_color = SURFACE_COLOR
            border_color = BORDER_COLOR
            text_color = TEXT_COLOR
            weight = "normal"
            border_width = 1.5

        draw_rect(
            pen,
            center_x=self.x,
            center_y=self.y,
            width=self.width,
            height=self.height,
            fill_color=fill_color,
            border_color=border_color,
            border_width=border_width,
        )
        draw_text(
            pen,
            x=self.x,
            y=self.y,
            text=self.label,
            color=text_color,
            size=self.font_size,
            weight=weight,
            align="center",
            v_center=True,
        )


class ResultModal:
    """Окно оповещения об окончании игры с кнопками «Заново» и «Меню»."""

    def __init__(
        self,
        title: str,
        subtitle: str,
        on_restart: Callable[[], None],
        on_menu: Callable[[], None],
        accent_color: str = SUCCESS_COLOR,
        badge_text: str = "",
    ) -> None:
        self.title = title
        self.subtitle = subtitle
        self.accent_color = accent_color
        self.badge_text = badge_text
        self.center_x = 0.0
        self.center_y = -48.0
        self.width = 430.0
        self.height = 206.0 if badge_text else 190.0

        btn_y = self.center_y - (52 if badge_text else 46)
        self.restart_button = Button(
            label="Заново",
            x=-84,
            y=btn_y,
            width=148,
            height=44,
            callback=on_restart,
            variant=ButtonVariant.PRIMARY,
            font_size=12,
        )
        self.menu_button = Button(
            label="Меню",
            x=84,
            y=btn_y,
            width=148,
            height=44,
            callback=on_menu,
            variant=ButtonVariant.SECONDARY,
            font_size=12,
        )

    def handle_click(self, x: float, y: float) -> bool:
        """Обрабатывает клики по кнопкам «Заново» и «Меню»."""
        for button in (self.restart_button, self.menu_button):
            if button.contains(x, y):
                button.callback()
                return True
        return False

    def draw(self, pen: turtle.Turtle) -> None:
        """Рисует карточку результата поверх игрового поля."""
        draw_rect(
            pen,
            center_x=self.center_x,
            center_y=self.center_y,
            width=self.width,
            height=self.height,
            fill_color=SURFACE_COLOR,
            border_color=self.accent_color,
            border_width=2.5,
        )
        # Верхняя цветная акцентная полоса карточки
        draw_rect(
            pen,
            center_x=self.center_x,
            center_y=self.center_y + self.height / 2 - 4,
            width=self.width,
            height=8,
            fill_color=self.accent_color,
            border_color=self.accent_color,
            border_width=1.0,
        )

        title_y = self.center_y + (54 if self.badge_text else 42)
        subtitle_y = self.center_y + (18 if self.badge_text else 6)

        draw_text(
            pen,
            x=self.center_x,
            y=title_y,
            text=self.title,
            color=self.accent_color,
            size=19,
            weight="bold",
            align="center",
            v_center=True,
        )
        draw_text(
            pen,
            x=self.center_x,
            y=subtitle_y,
            text=self.subtitle,
            color=TEXT_COLOR,
            size=11,
            weight="normal",
            align="center",
            v_center=True,
        )
        if self.badge_text:
            draw_text(
                pen,
                x=self.center_x,
                y=self.center_y - 10,
                text=self.badge_text,
                color=GOLD_COLOR,
                size=11,
                weight="bold",
                align="center",
                v_center=True,
            )

        self.restart_button.draw(pen)
        self.menu_button.draw(pen)


class TopHUD:
    """Единая верхняя панель управления для всех игр."""

    PANEL_BOTTOM = 216.0

    def __init__(
        self,
        on_menu: Callable[[], None],
        on_restart: Callable[[], None],
    ) -> None:
        self.menu_button = Button(
            label="Меню",
            x=-332,
            y=288,
            width=96,
            height=36,
            callback=on_menu,
            variant=ButtonVariant.SECONDARY,
            font_size=11,
        )
        self.restart_button = Button(
            label="Рестарт",
            x=-222,
            y=288,
            width=104,
            height=36,
            callback=on_restart,
            variant=ButtonVariant.PRIMARY,
            font_size=11,
        )
        self.extra_buttons: list[Button] = []
        self.status_text = ""
        self.status_color = TEXT_COLOR
        self.counter_text = ""

    def set_extra_buttons(self, buttons: list[Button]) -> None:
        """Устанавливает дополнительные кнопки переключения режима или сложности."""
        self.extra_buttons = buttons

    def set_status(self, text: str, color: str = TEXT_COLOR) -> None:
        """Обновляет строку статуса в верхней панели."""
        self.status_text = text
        self.status_color = color

    def set_counter(self, text: str) -> None:
        """Обновляет счётчик ходов и прогресса в верхней панели."""
        self.counter_text = text

    def handle_click(self, x: float, y: float) -> bool:
        """Проверяет клики по кнопкам HUD. Возвращает True, если клик обработан."""
        for button in [self.menu_button, self.restart_button, *self.extra_buttons]:
            if button.contains(x, y):
                button.callback()
                return True
        return False

    def draw(self, pen: turtle.Turtle) -> None:
        """Полностью перерисовывает верхнюю панель управления."""
        reset_pen(pen)

        # Белый фон панели
        draw_rect(
            pen,
            center_x=0,
            center_y=272,
            width=WINDOW_WIDTH + 4,
            height=112,
            fill_color=SURFACE_COLOR,
            border_color=None,
        )
        # Разделительная линия между HUD и игровой областью
        draw_line(
            pen,
            x1=-WINDOW_WIDTH / 2,
            y1=self.PANEL_BOTTOM,
            x2=WINDOW_WIDTH / 2,
            y2=self.PANEL_BOTTOM,
            color=DIVIDER_COLOR,
            width=1.5,
        )

        # Кнопки управления
        self.menu_button.draw(pen)
        self.restart_button.draw(pen)
        for button in self.extra_buttons:
            button.draw(pen)

        # Нижний ряд HUD: строка статуса слева и счётчик справа
        draw_text(
            pen,
            x=-380,
            y=240,
            text=self.status_text,
            color=self.status_color,
            size=12,
            weight="bold",
            align="left",
            v_center=True,
        )
        draw_text(
            pen,
            x=380,
            y=240,
            text=self.counter_text,
            color=MUTED_TEXT_COLOR,
            size=11,
            weight="normal",
            align="right",
            v_center=True,
        )


# === Общий класс игровой сетки ===


class GridBoard:
    """Прямоугольная сетка для перевода координат клика и расчёта центров ячеек."""

    def __init__(
        self,
        rows: int,
        cols: int,
        center_x: float,
        center_y: float,
        cell_size: float,
        gap: float = 0.0,
    ) -> None:
        self.rows = rows
        self.cols = cols
        self.center_x = center_x
        self.center_y = center_y
        self.cell_size = cell_size
        self.gap = gap

        self.total_width = cols * cell_size + max(0, cols - 1) * gap
        self.total_height = rows * cell_size + max(0, rows - 1) * gap
        self.left = center_x - self.total_width / 2
        self.top = center_y + self.total_height / 2

    def coords_to_cell(self, x: float, y: float) -> tuple[int, int] | None:
        """Переводит координаты (x, y) экрана в (row, col) сетки или возвращает None."""
        right = self.left + self.total_width
        bottom = self.top - self.total_height

        if not (self.left <= x <= right and bottom <= y <= self.top):
            return None

        step = self.cell_size + self.gap
        rel_x = x - self.left
        rel_y = self.top - y

        col = int(rel_x // step)
        row = int(rel_y // step)

        if not (0 <= row < self.rows and 0 <= col < self.cols):
            return None

        # Игнорируем клики, попавшие точно в отступ между ячейками
        if (rel_x % step) > self.cell_size or (rel_y % step) > self.cell_size:
            return None

        return row, col

    def cell_center(self, row: int, col: int) -> tuple[float, float]:
        """Возвращает экранные координаты центра ячейки (row, col)."""
        step = self.cell_size + self.gap
        cx = self.left + col * step + self.cell_size / 2
        cy = self.top - row * step - self.cell_size / 2
        return cx, cy

    def draw_cell(
        self,
        pen: turtle.Turtle,
        row: int,
        col: int,
        fill_color: str = SURFACE_COLOR,
        border_color: str = BORDER_COLOR,
        border_width: float = 1.5,
    ) -> None:
        """Рисует прямоугольную ячейку сетки в заданной позиции."""
        cx, cy = self.cell_center(row, col)
        draw_rect(
            pen,
            center_x=cx,
            center_y=cy,
            width=self.cell_size,
            height=self.cell_size,
            fill_color=fill_color,
            border_color=border_color,
            border_width=border_width,
        )

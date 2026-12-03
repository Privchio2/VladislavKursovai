"""Кадры теоретической части. Состояния сети совпадают с демонстрацией программы."""

from functools import lru_cache
from math import hypot, sin, tau

from PIL import ImageDraw, ImageFont


BG = "#0A111C"
PANEL = "#0E1B2A"
INSET = "#13253A"
BORDER = "#263B51"
EDGE = "#44607D"
BLUE = "#54C7FF"
GREEN = "#5DF4A5"
AMBER = "#FFBC67"
WHITE = "#F2F7FC"
SLATE = "#93A8C2"

EDGES = ((1, 2), (1, 3), (2, 4), (2, 5), (3, 4), (4, 6), (5, 6))
FIRST = (1, 2, 4, 6)
SECOND = (1, 3, 4, 2, 5, 6)
UPPER = (1, 2, 5, 6)
LOWER = (1, 3, 4, 6)
AFTER_FIRST = frozenset(zip(FIRST, FIRST[1:]))
AFTER_SECOND = frozenset(zip(UPPER, UPPER[1:])) | frozenset(zip(LOWER, LOWER[1:]))
LEFT = (100, 292, 1167, 965)
RIGHT = (1191, 292, 1820, 965)
LAYOUT = ((.095, .50), (.329, .232), (.329, .768), (.670, .768), (.670, .232), (.905, .50))


@lru_cache(maxsize=80)
def font(size, bold=False):
    family = "segoeuib.ttf" if bold else "segoeui.ttf"
    return ImageFont.truetype(f"C:/Windows/Fonts/{family}", size)


def text(d, x, y, value, size=28, fill=WHITE, bold=False, anchor="lt"):
    d.text((x, y), value, font=font(size, bold), fill=fill, anchor=anchor)


def clamp(value):
    return max(0.0, min(1.0, value))


def ease(value):
    value = clamp(value)
    return 1 - (1 - value) ** 3


def since(p, seconds, cue):
    return max(0, (p - cue) * seconds / p) if p else 0


def mix(base, target, amount):
    a = tuple(bytes.fromhex(base[1:]))
    b = tuple(bytes.fromhex(target[1:]))
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def box(d, bounds, fill=PANEL, outline=BORDER, radius=23, width=2):
    d.rounded_rectangle(bounds, radius=radius, fill=fill, outline=outline, width=width)


def pill(d, x, y, value, accent=BLUE, size=23):
    width = d.textlength(value, font=font(size, True)) + 36
    box(d, (x, y, x + width, y + size + 22), mix(PANEL, accent, .11), mix(PANEL, accent, .35), 16)
    text(d, x + 18, y + 11, value, size, accent, True)
    return width


def multiline(d, x, y, lines, size=26, fill=SLATE, gap=40):
    for i, line in enumerate(lines):
        text(d, x, y + gap * i, line, size, fill)


def card(d, x, y, width, header, lines, accent=BLUE, active=True, height=150):
    box(d, (x, y, x + width, y + height), INSET if active else PANEL,
        mix(PANEL, accent, .42) if active else BORDER, 18)
    if active:
        d.rounded_rectangle((x + 1, y + 20, x + 5, y + height - 20), radius=3, fill=accent)
    text(d, x + 22, y + 19, header, 29, WHITE if active else SLATE, True)
    multiline(d, x + 22, y + 62, lines, 24, SLATE, 34)


def rule(d, x1, y, x2):
    d.line((x1, y, x2, y), fill=BORDER, width=2)


def point(a, b, fraction):
    return (a[0] + (b[0] - a[0]) * fraction, a[1] + (b[1] - a[1]) * fraction)


def circle(d, center, radius, fill=None, outline=None, width=1):
    x, y = center
    d.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill, outline=outline, width=width)


def clipped(a, b, radius, offset=0):
    length = hypot(b[0] - a[0], b[1] - a[1])
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    start = (a[0] + dx * radius - dy * offset, a[1] + dy * radius + dx * offset)
    end = (b[0] - dx * radius - dy * offset, b[1] - dy * radius + dx * offset)
    return start, end


def arrow(d, a, b, color, width=6, progress=1.0, dashed=False, size=15):
    b = point(a, b, progress)
    length = hypot(b[0] - a[0], b[1] - a[1])
    if length < 1:
        return
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    size = min(size, length)
    tip_base = (b[0] - size * dx, b[1] - size * dy)
    if dashed:
        for start in range(0, max(0, int(length - size)), 24):
            d.line((point(a, b, start / length),
                    point(a, b, min(start + 13, length - size) / length)), fill=color, width=width)
    else:
        d.line((a, tip_base), fill=color, width=width)
    d.polygon((b, (tip_base[0] - dy * size * .53, tip_base[1] + dx * size * .53),
               (tip_base[0] + dy * size * .53, tip_base[1] - dx * size * .53)), fill=color)


def tag(d, center, value, color):
    x, y = center
    w = d.textlength(value, font=font(23, True))
    box(d, (x - w / 2 - 11, y - 17, x + w / 2 + 11, y + 18), PANEL, BORDER, 9, 1)
    text(d, x, y, value, 23, color, True, "mm")


def packets(d, geometry, path, color, seconds, period=4.5):
    route = [(edge, *geometry[edge]) for edge in zip(path, path[1:]) if edge in geometry]
    distance = [hypot(b[0] - a[0], b[1] - a[1]) for _, a, b in route]
    if not distance:
        return
    for offset in (0.0, .13):
        remaining = ((seconds / period + offset) % 1) * (sum(distance) + 60)
        for (edge, start, end), length in zip(route, distance):
            if remaining <= length:
                pos = point(start, end, remaining / length)
                tint = AMBER if edge == (4, 2) else color
                circle(d, pos, 11, mix(PANEL, tint, .30))
                circle(d, pos, 5.5, tint)
                break
            remaining -= length


def node(d, center, value, tint, radius, seconds=None):
    if seconds is not None:
        pulse = (sin(tau * seconds / 2.4) + 1) / 2
        circle(d, center, radius + 7 + 4 * pulse, outline=mix(PANEL, tint, .22 + .12 * pulse), width=3)
    circle(d, center, radius, mix(PANEL, tint, .16), tint, 3)
    text(d, *center, str(value), round(radius * 1.06), WHITE, True, "mm")


def graph(d, seconds, bounds=LEFT, heading=None, subtitle=None, *, reveal=1, edges=EDGES,
          path=(), extra_path=(), flow=frozenset(), blocked=(), labels="capacity",
          active=(), visited=(), reverse=False, pulse=True, framed=True, cut=False,
          residual=False, terminals=True, scan=(), reverse_label="+1", edge_seconds=None):
    x1, y1, x2, y2 = bounds
    if framed:
        box(d, bounds)
        text(d, x1 + 31, y1 + 24, heading or "Сеть из шести вершин", 32, WHITE, True)
        rule(d, x1 + 31, y1 + 77, x2 - 31)
        if subtitle:
            text(d, x1 + 31, y2 - 51, subtitle, 25, SLATE)
    top = y1 + (99 if framed else 18)
    bottom = y2 - (76 if framed else 36)
    radius = 30 if x2 - x1 > 1040 else 26
    centers = {i: (x1 + (x2 - x1) * cx, top + (bottom - top) * cy)
               for i, (cx, cy) in enumerate(LAYOUT, 1)}
    for x in range(x1 + 32, x2 - 24, 41):
        for y in range(top + 6, bottom - 2, 41):
            circle(d, (x, y), 1.5, "#273B52")
    if cut:
        split_x = x1 + round((x2 - x1) * .204)
        for y in range(top + 45, bottom - 28, 24):
            d.line((split_x, y, split_x, y + 12), fill=AMBER, width=3)
        text(d, split_x, top + 8, "РАЗРЕЗ", 20, AMBER, True, "mt")
    route = set(zip(path, path[1:])) | set(scan)
    route_extra = set(zip(extra_path, extra_path[1:]))
    geometry = {}
    annotations = []
    for index, edge in enumerate(edges):
        a, b = edge
        fraction = (ease((reveal - .19 - index * .055) / .16) if edge_seconds is None else
                    ease((edge_seconds - index * .28) / .86))
        if fraction <= 0:
            continue
        start, end = clipped(centers[a], centers[b], radius + 2)
        geometry[edge] = (start, end)
        tint = GREEN if edge in flow else EDGE
        if edge in route:
            tint = BLUE
        if edge in route_extra:
            tint = GREEN
        if edge in blocked:
            tint = AMBER
        if residual and edge in flow:
            tint = "#344355"
        if tint != EDGE and (edge in route or edge in route_extra):
            arrow(d, start, end, mix(PANEL, tint, .24), 17, fraction, size=19)
        arrow(d, start, end, tint, 7 if tint != EDGE else 4, fraction, size=16)
        if labels and fraction > .83:
            mx, my = point(start, end, .46)
            dx, dy = end[0] - start[0], end[1] - start[1]
            length = hypot(dx, dy)
            side = -1 if edge in ((1, 2), (2, 5), (5, 6)) else 1
            if edge == (2, 4) and reverse:
                side = -1
            distance = 25 if edge not in ((2, 4), (4, 6)) else 29
            center = (mx - side * dy / length * distance, my + side * dx / length * distance)
            value = "1" if labels == "capacity" else ("1 / 1" if edge in flow else "0 / 1")
            if labels == "residual":
                value = "0" if edge in flow else "1"
            annotations.append((center, value, tint if tint != EDGE else SLATE))
    if reverse:
        start, end = clipped(centers[4], centers[2], radius + 2, -18)
        geometry[(4, 2)] = (start, end)
        arrow(d, start, end, mix(PANEL, AMBER, .23), 13, dashed=True, size=17)
        arrow(d, start, end, AMBER, 5, dashed=True, size=17)
        if labels:
            mx, my = point(start, end, .42)
            dx, dy = end[0] - start[0], end[1] - start[1]
            length = hypot(dx, dy)
            annotations.append(((mx + dy / length * 27, my - dx / length * 27), reverse_label, AMBER))
    if pulse:
        if path:
            packets(d, geometry, path, BLUE, seconds)
        if extra_path:
            packets(d, geometry, extra_path, GREEN, seconds + .7)
    for center, value, tint in annotations:
        tag(d, center, value, tint)
    for value, center in centers.items():
        fraction = ease((reveal - (value - 1) * .044) / .16)
        if fraction <= 0:
            continue
        tint = BLUE if value in path or value in visited else EDGE
        if terminals and value == 1:
            tint = BLUE
        if terminals and value == 6:
            tint = GREEN
        if value in active:
            tint = AMBER
        node(d, center, value, tint, radius * (.70 + .30 * fraction), seconds if value in active else None)
    if terminals:
        for vertex, role, tint in ((1, "ИСТОЧНИК", BLUE), (6, "СТОК", GREEN)):
            if reveal > (.15 if vertex == 1 else .42):
                x, y = centers[vertex]
                text(d, x, y + radius + 17, role, 18, tint, True, "mt")


def route_text(path):
    return " → ".join(map(str, path))


def right_panel(d, title, description=None):
    x, y, xx, yy = RIGHT
    box(d, RIGHT)
    text(d, x + 29, y + 24, title, 32, WHITE, True)
    rule(d, x + 29, y + 77, xx - 29)
    if description:
        text(d, x + 29, yy - 50, description, 23, SLATE)


def cover(d, p, seconds):
    appear = ease(seconds / 1.2)
    x = 101 + round(24 * (1 - appear))
    text(d, x, 146, "КУРСОВАЯ РАБОТА", 26, mix(BG, BLUE, appear), True)
    d.line((x, 196, x + 720, 196), fill=BORDER, width=2)
    text(d, x, 231, "МАКСИМАЛЬНЫЙ", 78, mix(BG, WHITE, appear), True)
    text(d, x, 326, "ПОТОК В СЕТИ", 88, mix(BG, WHITE, appear), True)
    text(d, x, 445, "Алгоритм Эдмондса — Карпа", 40, BLUE)
    text(d, x, 569, "Студент Пшеницын Владислав Андреевич", 29, WHITE, True)
    text(d, x, 618, "Дисциплина «Языки программирования»", 27, SLATE)
    right = (921, 186, 1820, 857)
    box(d, right, "#0D1928")
    graph(d, seconds, right, framed=False, reveal=min(1, seconds / 3.0),
          labels="flow" if p >= .76 else "capacity",
          path=FIRST if .45 <= p < .76 else (),
          extra_path=UPPER if p >= .76 else (),
          flow=AFTER_SECOND if p >= .76 else frozenset())
    if .45 <= p < .76:
        card(d, x, 741, 713, "Сколько можно пропустить через сеть?",
             ("У каждого канала есть предел.",), BLUE, height=113)
    elif p >= .76:
        card(d, x, 741, 713, "Два пути. Один максимальный поток.",
             ("Проследим, как алгоритм получает ответ.",), GREEN, height=113)


def task(d, p, seconds):
    phase = (p >= .255) + (p >= .527) + (p >= .791)
    graph(d, seconds, heading="Направленная сеть",
          subtitle="Ребро показывает, в какую сторону может идти поток." if phase else
                   "Вершины обозначают пункты сети.",
          reveal=min(1, .06 + seconds / 4.0), labels="capacity" if phase >= 1 else None,
          path=LOWER if phase >= 3 else (), active=(1, 6) if phase == 2 else (),
          terminals=phase >= 2, edge_seconds=since(p, seconds, .17))
    right_panel(d, "Условия задачи")
    items = (
        ("Вершины", ("Пункты отправления, назначения", "и промежуточные узлы."), BLUE),
        ("Направление и ёмкость", ("Ёмкость ограничивает поток", "по одному ребру."), BLUE),
        ("Источник и сток", ("Из источника поток выходит.", "В стоке он завершается."), GREEN),
    )
    for index, (header, lines, accent) in enumerate(items):
        card(d, 1220, 392 + index * 149, 571, header, lines, accent,
             active=index == min(phase, 2), height=130)
    if phase == 3:
        pill(d, 1220, 864, "Цель — доставить как можно больше", GREEN, 23)


def matrix(d, highlight, stage, seconds):
    x1, y1, x2, y2 = LEFT
    box(d, LEFT)
    text(d, x1 + 31, y1 + 24, "Матрица пропускных способностей", 32, WHITE, True)
    rule(d, x1 + 31, y1 + 77, x2 - 31)
    start_x, start_y = 222, 459
    width, height = 126, 62
    text(d, 628, 405, "Столбец j — куда", 25, SLATE, anchor="mt")
    text(d, 142, 510, "i", 27, BLUE, True)
    d.line((157, 554, 157, 795), fill=BORDER, width=2)
    for row in range(7):
        for col in range(7):
            x, y = start_x + col * width, start_y + row * height
            if row == 0 and col == 0:
                continue
            entry = (row, col)
            value = str(row or col) if not row or not col else str(int(entry in EDGES))
            chosen = entry == highlight or entry == highlight[::-1]
            color = BLUE if entry == highlight else AMBER
            fill = mix(INSET, color, .18 + .04 * sin(seconds * tau / 2.9)) if chosen else INSET
            border = color if chosen else BORDER
            box(d, (x, y, x + width - 8, y + height - 8), fill, border, 9)
            tint = color if chosen else (WHITE if value == "1" or not row or not col else SLATE)
            text(d, x + (width - 8) / 2, y + (height - 8) / 2, value, 26, tint, True, "mm")
    caption = "Строка i — откуда  •  Столбец j — куда"
    if stage >= 2:
        caption = "C[2][4] = 1,  а C[4][2] = 0"
    text(d, x1 + 31, y2 - 53, caption, 25, SLATE)


def model(d, p, seconds):
    phase = (p >= .315) + (p >= .50) + (p >= .649) + (p >= .838)
    if phase == 0:
        graph(d, seconds, heading="Граф G = (V, E)", subtitle="Источник — 1. Сток — 6.",
              labels="capacity", active=(1, 6) if p >= .14 else ())
    else:
        matrix(d, (2, 4) if phase >= 2 else (1, 2), phase, seconds)
    right_panel(d, "Модель потока")
    card(d, 1220, 392, 571, "G = (V, E)", ("V — вершины, E — направленные рёбра.",),
         BLUE, phase <= 1, 113)
    card(d, 1220, 517, 571, "0 ≤ f(i, j) ≤ C[i][j]", ("Поток по ребру ограничен ёмкостью.",),
         BLUE, phase in (2, 3), 113)
    card(d, 1220, 642, 571, "Сохранение потока",
         ("В промежуточной вершине", "входящий поток равен исходящему."), GREEN, phase == 3, 130)
    card(d, 1220, 785, 571, "Величина потока",
         ("Выход из источника минус вход в него.",), GREEN, phase == 4, 113)


def example(d, p, seconds):
    phase = (p >= .189) + (p >= .475) + (p >= .61) + (p >= .746)
    shared = ((1, 2),) if phase in (2, 3) else ()
    path = (FIRST if phase == 2 else UPPER) if phase >= 2 else ()
    graph(d, seconds, heading="Одна сеть, разные маршруты",
          subtitle="Оба маршрута используют ребро 1 → 2." if shared else
                   "У каждого направления своя единичная ёмкость.",
          labels=None if phase == 0 else "capacity", path=path, blocked=shared,
          extra_path=LOWER if phase == 4 else (),
          reveal=min(1, .2 + seconds / 5.5))
    right_panel(d, "Маршруты от 1 к 6")
    if phase < 4:
        card(d, 1220, 392, 571, route_text(FIRST), ("Через вершины 2 и 4.",), BLUE, phase == 2, 123)
        card(d, 1220, 527, 571, route_text(UPPER), ("Через вершины 2 и 5.",), BLUE, phase == 3, 123)
        card(d, 1220, 684, 571, "Общий участок 1 → 2", ("Через него проходит только 1 единица.",),
             AMBER, phase >= 2, 126)
    else:
        card(d, 1220, 392, 571, route_text(UPPER), ("Первая единица.",), BLUE, True, 123)
        card(d, 1220, 527, 571, route_text(LOWER), ("Вторая единица.",), GREEN, True, 123)
        card(d, 1220, 684, 571, "Без общих рёбер", ("По двум маршрутам проходят 2 единицы.",),
             GREEN, True, 126)


def saturation(d, p, seconds):
    phase = (p >= .272) + (p >= .592) + (p >= .806)
    if phase == 0:
        applied = p >= .075
        path, blocked = FIRST, AFTER_FIRST if applied else ()
    elif phase == 1:
        applied = True
        path = LOWER if p < .43 else UPPER
        blocked = ((4, 6),) if p < .43 else ((1, 2),)
    else:
        applied = True
        path, blocked = (), ()
    subtitle = ("Текущий поток = 1. Занятые рёбра достигли своего предела." if applied else
                "Первый найденный маршрут проходит через вершины 2 и 4.")
    if phase == 2:
        subtitle = "Подписи показывают, сколько ещё можно отправить по ребру."
    if phase == 3:
        subtitle = "Оранжевый пунктир показывает один доступный обратный переход."
    graph(d, seconds, heading="Первый выбор ограничивает следующие",
          subtitle=subtitle, flow=AFTER_FIRST if applied else frozenset(),
          path=path, blocked=blocked, labels="residual" if phase >= 2 else "flow",
          active=(4,) if phase == 1 and p < .43 else (),
          reverse=phase == 3, residual=phase >= 2, pulse=phase == 0 and not applied)
    right_panel(d, "Занятые рёбра")
    card(d, 1220, 392, 571, route_text(FIRST), ("Первый путь забирает 1 единицу.",),
         GREEN, phase == 0, 123)
    card(d, 1220, 530, 571, "Дальше по прямой — 0",
         ("4 → 6 занято для нижнего пути.", "1 → 2 занято для верхнего пути."),
         AMBER, phase == 1, 142)
    card(d, 1220, 687, 571, "Остаток C − f", ("На 4 → 6 остаток 1 − 1 = 0.",),
         BLUE, phase == 2, 118)
    if phase == 3:
        pill(d, 1220, 845, "Можно отменить ранее отправленное", AMBER, 23)


def bottleneck(d, seconds, capacity, applied, title):
    box(d, LEFT)
    x, y, xx, yy = LEFT
    text(d, x + 31, y + 24, title, 32, WHITE, True)
    rule(d, x + 31, y + 77, xx - 31)
    centers = ((209, 598), (476, 598), (743, 598), (1010, 598))
    for i, value in enumerate(capacity):
        ax, bx = clipped(centers[i], centers[i + 1], 29)
        fraction = ease((seconds - i * .29) / 1.10)
        color = AMBER if value == min(capacity) else BLUE
        arrow(d, ax, bx, mix(PANEL, color, .30), 12, fraction)
        arrow(d, ax, bx, GREEN if applied else color, 5, fraction)
        if fraction > .7:
            cx, cy = point(ax, bx, .5)
            tag(d, (cx, cy - 34), str(value - (3 if applied else 0)), color)
    for index, center in enumerate(centers):
        node(d, center, ("S", "A", "B", "T")[index], BLUE, 28)
    if applied:
        text(d, 631, 759, "Прямые остатки уменьшились на 3", 40, GREEN, True, "mt")
        for i in range(3):
            ax, bx = clipped((centers[i + 1][0], 660), (centers[i][0], 660), 32)
            arrow(d, ax, bx, AMBER, 4, dashed=True)
            tag(d, (point(ax, bx, .5)[0], 695), "+3", AMBER)
        text(d, 631, 836, "Обратные остатки выросли на 3", 27, AMBER, anchor="mt")
    else:
        text(d, 631, 748, "min(5, 3, 4) = 3", 48, AMBER, True, "mt")
        text(d, 631, 821, "Даже широкие участки передадут только три единицы.", 26, SLATE, anchor="mt")


def ford_fulkerson(d, p, seconds):
    phase = (p >= .267) + (p >= .571) + (p >= .781)
    if phase == 0:
        graph(d, seconds, heading="Поиск в остаточной сети",
              subtitle="На старте остатки равны исходным ёмкостям.",
              labels="residual", path=FIRST if seconds >= 2 else ())
    elif phase in (1, 2):
        bottleneck(d, since(p, seconds, .267), (5, 3, 4), phase == 2,
                   "Минимум на маршруте" if phase == 1 else "Обновление после прибавки")
    else:
        graph(d, seconds, heading="Продолжаем, пока есть путь",
              subtitle="Если сток недостижим в остаточной сети, поток максимален.",
              labels="residual", path=SECOND, flow=AFTER_FIRST, reverse=True, residual=True)
    right_panel(d, "Один цикл метода")
    items = (
        ("Найти путь", ("Идём по положительным остаткам.",), BLUE),
        ("Вычислить минимум", ("Самый узкий участок задаёт прибавку.",), AMBER),
        ("Увеличить поток", ("Обновляем прямые и обратные остатки.",), GREEN),
        ("Повторить поиск", ("Нет пути — достигнут максимум.",), BLUE),
    )
    for index, (header, lines, color) in enumerate(items):
        card(d, 1220, 392 + index * 127, 571, header, lines, color, phase == index, 112)


BFS_STATES = (
    (0.00, (), (), 0, (), "Ищем путь с наименьшим числом рёбер."),
    (0.228, (1,), (1,), 1, (), "Кладём источник в очередь."),
    (0.31, (2,), (1, 2), 1, ((1, 2),), "Вершина 2 обнаружена из вершины 1."),
    (0.37, (2, 3), (1, 2, 3), 1, ((1, 2), (1, 3)), "В очередь добавлена вершина 3."),
    (0.47, (3, 4), (1, 2, 3, 4), 2, ((2, 4),), "Обрабатываем 2. Найдена вершина 4."),
    (0.51, (3, 4, 5), (1, 2, 3, 4, 5), 2, ((2, 4), (2, 5)), "Предок вершин 4 и 5 — вершина 2."),
    (0.58, (4, 5), (1, 2, 3, 4, 5), 3, ((3, 4),), "Вершина 4 уже посещена. Предок прежний."),
    (0.633, (5,), (1, 2, 3, 4, 5), 4, ((4, 6),), "Проверяем ребро 4 → 6."),
    (0.68, (5,), (1, 2, 3, 4, 5, 6), 6, ((4, 6),), "Найден сток. Поиск останавливается."),
    (0.75, (5,), (1, 2, 3, 4, 5, 6), 0, (), "Восстанавливаем путь по предкам."),
    (0.865, (5,), (1, 2, 3, 4, 5, 6), 0, (), "Минимум на трёх переходах равен 1."),
)
BFS_PARENTS = {1: "—", 2: "1", 3: "1", 4: "2", 5: "2", 6: "4"}


def breadth_first(d, p, seconds):
    gate, queue, visited, current, scan, caption = next(
        state for state in reversed(BFS_STATES) if p >= state[0])
    age = since(p, seconds, gate)
    recovered = p >= .75
    applied = p >= .95
    path = FIRST if recovered else ()
    graph(d, seconds, heading="Поиск по слоям", subtitle=caption, path=path,
          scan=scan, active=(current,) if current else (), visited=visited,
          labels="flow" if applied else "residual", flow=AFTER_FIRST if applied else frozenset())
    right_panel(d, "Очередь FIFO")
    text(d, 1221, 406, "Из начала берём следующую вершину.", 24, SLATE)
    if queue:
        for i, value in enumerate(queue):
            arrival = ease((age - i * .06) / .60)
            x = 1222 + i * 87 + 14 * (1 - arrival)
            box(d, (x, 454, x + 72, 524), INSET, BLUE if i == 0 else BORDER, 14)
            text(d, x + 36, 490, str(value), 36, WHITE, True, "mm")
        text(d, 1258, 536, "начало", 19, BLUE, anchor="mt")
    else:
        box(d, (1222, 454, 1790, 524), INSET, BORDER, 14)
        text(d, 1505, 487, "Очередь пуста", 27, SLATE, anchor="mm")
    rule(d, 1220, 575, 1790)
    text(d, 1221, 606, "Массив предков", 28, WHITE, True)
    for i in range(1, 7):
        x = 1221 + (i - 1) * 96
        tint = BLUE if i in visited else BORDER
        if i in FIRST and recovered:
            tint = GREEN
        box(d, (x, 659, x + 83, 758), INSET, tint, 11)
        text(d, x + 41, 680, str(i), 22, SLATE, True, "mm")
        text(d, x + 41, 727, BFS_PARENTS[i] if i in visited else "·", 32, WHITE, True, "mm")
    if p >= .865:
        card(d, 1221, 791, 568, "Δ = min(1, 1, 1) = 1",
             ("Добавляем единицу потока.",), GREEN, True, 113)
    elif recovered:
        card(d, 1221, 791, 568, "6 ← 4 ← 2 ← 1",
             ("Читаем цепочку от источника к стоку.",), BLUE, True, 113)
    elif current:
        card(d, 1221, 791, 568, f"Текущая вершина: {current}",
             ("Голубым отмечены найденные вершины.",), BLUE, True, 113)


def edge_comparison(d, phase, canceled):
    right_panel(d, "Что происходит с 2 → 4")
    first, second = (1286, 525), (1720, 525)
    for index, (start, end, tint) in enumerate(((first, second, BLUE), (second, first, AMBER))):
        start, end = clipped(start, end, 35, -28 if index == 0 else -35)
        active = phase == index
        if index == 0 or not canceled:
            arrow(d, start, end, mix(PANEL, tint, .28) if not active else tint, 6,
                  progress=1.0, dashed=index == 1, size=17)
    node(d, first, 2, BLUE, 29)
    node(d, second, 4, BLUE, 29)
    text(d, 1503, 434, "Исходное ребро", 24, SLATE, anchor="mt")
    tag(d, (1503, 474), "0 / 1" if canceled else "1 / 1", BLUE if canceled else GREEN)
    text(d, 1503, 590, "Обратный переход", 24, AMBER, anchor="mt")
    tag(d, (1503, 560), "использован" if canceled else "остаток 1", AMBER)
    if phase == 0:
        card(d, 1221, 666, 568, "Свободный остаток вперёд: 0",
             ("Ребро занято. Назад можно снять", "одну уже отправленную единицу."),
             AMBER, True, 145)
    elif phase == 1:
        card(d, 1221, 666, 568, "4 → 2 отменяет 2 → 4",
             ("Снимаем с исходного ребра 1 единицу.",), AMBER, True, 135)
    else:
        card(d, 1221, 666, 568, "Две единицы после переноса",
             ("2 отправляет поток через 5.", "4 принимает поток теперь из 3."),
             GREEN, True, 145)
    if phase == 3:
        text(d, 1223, 858, "Пунктир — использованный обратный ход.", 23, AMBER)


def residual_network(d, p, seconds):
    phase = (p >= .333) + (p >= .556) + (p >= .838)
    canceled = p >= .49
    graph(d, seconds, heading="Как перераспределяется поток",
          subtitle=(
              "На 2 → 4 занята одна единица, а обратно можно отменить одну.",
              "По остатку 4 → 2 отменяем уже отправленный поток.",
              "Поток сохранён в каждой промежуточной вершине.",
              "Оранжевый пунктир показывает использованный обратный ход.",
          )[phase],
          flow=AFTER_SECOND if canceled else AFTER_FIRST, labels="flow",
          path=SECOND if phase == 1 else (),
          extra_path=UPPER if phase == 2 else (),
          reverse=phase != 2, reverse_label="−1" if canceled else "+1",
          active=(2, 4) if phase == 1 else ())
    edge_comparison(d, phase, canceled)


def iteration_panel(d, phase, total):
    right_panel(d, "Ход вычисления")
    info = (
        ("Первый поиск", (route_text(FIRST), "Минимальный остаток равен 1."), BLUE),
        ("Второй поиск", (route_text(SECOND), "Обратный ход отменяет 1 на 2 → 4."), AMBER),
        ("Третий поиск", ("Из источника нет доступного хода.", "Верхняя граница — ёмкость разреза."), GREEN),
    )
    for index, (header, lines, tint) in enumerate(info):
        card(d, 1220, 392 + index * 134, 571, header, lines, tint, phase == index + 1 or
             (index == 2 and phase == 4), 124)
    text(d, 1222, 830, "Максимальный поток" if phase >= 3 else "Текущий поток", 26, SLATE)
    text(d, 1786, 854, str(total), 63, GREEN if total else WHITE, True, "rm")
    if phase == 4:
        text(d, 1222, 879, "C[1][2] + C[1][3] = 2", 26, AMBER, True)


def full_example(d, p, seconds):
    phase = (p >= .202) + (p >= .399) + (p >= .671) + (p >= .798)
    first_applied = p >= .32
    second_applied = p >= .595
    total = int(first_applied) + int(second_applied)
    flow = AFTER_SECOND if second_applied else (AFTER_FIRST if first_applied else frozenset())
    subtitle = (
        "Источник — 1. Сток — 6. Изначально потока нет.",
        "Путь из трёх рёбер пропускает одну единицу.",
        "Одна единица отменяется на 2 → 4. Общий поток растёт.",
        "Оба ребра из источника насыщены. Поиск завершается.",
        "Разрез отделяет источник от остальных вершин. Ёмкость равна 2.",
    )[phase]
    draw_path = FIRST if phase == 1 else (SECOND if phase == 2 else ())
    graph(d, seconds, heading=("Исходная сеть", "Первое увеличение", "Второе увеличение",
                               "Нового пути нет", "Разрез подтверждает ответ")[phase],
          subtitle=subtitle, flow=flow, labels="flow", path=draw_path,
          reverse=phase == 2, reverse_label="−1" if second_applied else "+1",
          blocked=((1, 2), (1, 3)) if phase >= 3 else (), cut=phase == 4,
          active=(1,) if phase == 3 else (), pulse=not second_applied)
    iteration_panel(d, phase, total)


def draw(im, scene, p, seconds):
    """Рисует содержимое кадра поверх общего фона и заголовка."""
    drawing = {
        1: cover, 2: task, 3: model, 4: example,
        5: saturation, 6: ford_fulkerson, 7: breadth_first,
        8: residual_network, 9: full_example,
    }
    if scene in drawing:
        drawing[scene](ImageDraw.Draw(im), p, seconds)

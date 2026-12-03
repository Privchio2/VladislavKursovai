"""Сцены о реализации и проверке программы."""

from functools import lru_cache
from math import hypot
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


FONT_DIR = Path("C:/Windows/Fonts")
ASSETS = Path(__file__).with_name("assets")
BG = "#0A111C"
PANEL = "#101B2A"
WELL = "#0D1724"
STROKE = "#263B51"
EDGE = "#44607D"
BLUE = "#54C7FF"
GREEN = "#5DF4A5"
AMBER = "#FFBC67"
WHITE = "#F2F7FC"
MUTED = "#93A8C2"


@lru_cache(maxsize=64)
def font(size, face):
    family = {"regular": "segoeui", "bold": "segoeuib", "mono": "consola"}
    return ImageFont.truetype(str(FONT_DIR / (family[face] + ".ttf")), size)


def text(d, xy, label, size, color=WHITE, face="regular", anchor="lt"):
    d.text(xy, label, font=font(size, face), fill=color, anchor=anchor)


def lines(d, x, y, labels, size=32, color=MUTED, gap=44):
    for i, label in enumerate(labels):
        text(d, (x, y + gap * i), label, size, color)


def box(d, xy, color=PANEL, outline=STROKE, radius=24):
    d.rounded_rectangle(xy, radius=radius, fill=color, outline=outline, width=2)


def ease(value):
    value = max(0.0, min(1.0, value))
    return 1 - (1 - value) ** 3


def fade(color, amount, base=BG):
    a = bytes.fromhex(base[1:])
    b = bytes.fromhex(color[1:])
    return tuple(round(x + amount * (y - x)) for x, y in zip(a, b))


def arrow(d, a, b, color=EDGE, width=4, head=14):
    ax, ay = a
    bx, by = b
    length = hypot(bx - ax, by - ay)
    if length <= head:
        return
    dx, dy = (bx - ax) / length, (by - ay) / length
    stem = (bx - dx * head * 0.6, by - dy * head * 0.6)
    d.line((a, stem), fill=color, width=width)
    left = (bx - dx * head + dy * head * 0.55, by - dy * head - dx * head * 0.55)
    right = (bx - dx * head - dy * head * 0.55, by - dy * head + dx * head * 0.55)
    d.polygon((b, left, right), fill=color)


def label(d, xy, value, color=MUTED):
    text(d, xy, value, 23, color, "bold")


def architecture(d, p, seconds):
    modules = (
        ("Graph", "Матрица", ("Вершины и ёмкости",), BLUE),
        ("EdmondsKarp", "Алгоритм", ("BFS и остатки",), BLUE),
        ("MainForm", "Windows Forms", ("События и таймер",), GREEN),
        ("GraphCanvas", "Визуализация", ("Рёбра и подсветка",), GREEN),
    )
    x_values = (100, 550, 1000, 1450)
    box(d, (100, 338, 1820, 389), WELL, STROKE, 15)
    text(d, (125, 351), "Обычный C++ · модель и расчёт", 24, BLUE, "bold")
    text(d, (1025, 351), "C++/CLI · Windows Forms · Visual Studio 2022", 24, GREEN, "bold")
    active = 0 if p < 0.24 else 1 if p < 0.48 else 2 if p < 0.62 else 3
    for i, x in enumerate(x_values[:-1]):
        cue = (0.24, 0.48, 0.62)[i]
        gate = ease((p - cue) / 0.025)
        arrow(d, (x + 365, 526), (x + 438, 526), fade(BLUE, gate, EDGE), 4, 15)
        if 0 < gate < 1:
            dx = x + 373 + 47 * gate
            d.ellipse((dx - 5, 521, dx + 5, 531), fill=BLUE if i < 2 else GREEN)
    for i, (x, (name, role, detail, color)) in enumerate(zip(x_values, modules)):
        a = ease(seconds * 2.7 - 0.27 * i)
        y = 420 + round(14 * (1 - a))
        on = i == active
        box(d, (x, y, x + 370, y + 230), PANEL, fade(color, 0.68 if on else 0.12, STROKE))
        d.rounded_rectangle((x + 30, y + 30, x + 68, y + 35), radius=3, fill=color)
        label(d, (x + 30, y + 58), role, color if on else MUTED)
        text(d, (x + 30, y + 104), name, 41, WHITE, "mono")
        lines(d, x + 30, y + 173, detail, 27)
    box(d, (100, 732, 1820, 882), WELL)
    label(d, (132, 759), "ПОСЛЕ НАЖАТИЯ «СЛЕДУЮЩИЙ ШАГ»", MUTED)
    for x, value in ((132, "NextStep(...)"), (626, "FlowStep"), (1126, "Журнал и отрисовка")):
        text(d, (x, 812), value, 38, BLUE if x < 1000 else GREEN, "mono" if x < 1000 else "bold")
    arrow(d, (421, 836), (590, 836), EDGE, 4)
    arrow(d, (825, 836), (1090, 836), EDGE, 4)
    if p > 0.74:
        text(d, (100, 937), "Тесты вызывают алгоритм напрямую, без запуска формы.", 30, MUTED)


UI_STAGES = (
    ("graph_creation.png", "Вершины", ("Щелчок по свободному месту", "добавляет вершину.", "Предел — 20 вершин."), "Щелчок → вершина", (0.020, 0.299, 0.599, 0.790), BLUE),
    ("capacity_dialog.png", "Ребро", ("Выберите начало и конец.", "Введите целую пропускную", "способность."), "Две вершины → ребро", (0.073, 0.298, 0.726, 0.692), BLUE),
    ("matrix.png", "Матрица", ("Строка — начало ребра.", "Столбец — конец.", "Ноль удаляет ребро."), "Таблица ↔ граф", (0.612, 0.300, 0.978, 0.554), BLUE),
    ("terminals.png", "Источник и сток", ("Разные номера определяют,", "откуда и куда должен идти", "поток."), "Источник 1 → сток 6", (0.021, 0.188, 0.687, 0.693), BLUE),
    ("step1.png", "Первый шаг", ("Один запуск BFS на шаг.", "Автозапуск использует", "тот же шаг по таймеру."), "1 → 2 → 4 → 6", (0.021, 0.190, 0.626, 0.790), GREEN),
    ("step2.png", "Второй шаг", ("Синим выделен путь.", "Оранжевый пунктир", "показывает отмену."), "1 → 3 → 4 → 2 → 5 → 6", (0.053, 0.365, 0.581, 0.673), AMBER),
    ("completed.png", "Результат", ("Новый поиск больше", "не находит путь.", "Максимальный поток — 2."), "Текущий 2 · максимум 2", (0.000, 0.000, 1.000, 1.000), GREEN),
)
UI_STARTS = (0.0, 0.09, 0.22, 0.36, 0.46, 0.70, 0.86)


@lru_cache(maxsize=24)
def screenshot(name, crop, max_width, max_height):
    path = ASSETS / name
    if not path.is_file():
        return None
    with Image.open(path) as source:
        picture = source.convert("RGB")
    if picture.width > 600:
        x1, y1, x2, y2 = crop
        picture = picture.crop((round(picture.width * x1), round(picture.height * y1),
                                round(picture.width * x2), round(picture.height * y2)))
    scale = min(max_width / picture.width, max_height / picture.height)
    size = (round(picture.width * scale), round(picture.height * scale))
    return picture.resize(size, Image.Resampling.LANCZOS)


def place_screenshot(im, d, name, crop, center, bounds):
    pic = screenshot(name, crop, *bounds)
    if pic is None:
        raise FileNotFoundError(ASSETS / name)
    dx, dy = center[0] - pic.width // 2, center[1] - pic.height // 2
    d.rounded_rectangle((dx - 3, dy - 3, dx + pic.width + 3, dy + pic.height + 3),
                        radius=6, fill=STROKE)
    im.paste(pic, (dx, dy))
    return dx, dy, pic.width, pic.height


def app_demo(im, d, p):
    state = sum(p >= start for start in UI_STARTS) - 1
    name, title, detail, event, crop, accent = UI_STAGES[state]
    duration = (UI_STARTS[state + 1] if state + 1 < len(UI_STARTS) else 1.0) - UI_STARTS[state]
    local = max(0, p - UI_STARTS[state]) / duration
    entry = ease(local * 11)
    box(d, (100, 316, 1214, 948), WELL)
    if state == 1 and local > 0.31:
        place_screenshot(im, d, name, (0.330, 0.374, 0.666, 0.630), (657, 633), (1060, 560))
    elif state == 3 and local > 0.21:
        place_screenshot(im, d, name, (0.022, 0.192, 0.183, 0.287), (657, 430), (1030, 158))
        place_screenshot(im, d, name, (0.058, 0.376, 0.587, 0.671), (657, 719), (1030, 373))
    elif state == 4 and local > 0.34:
        place_screenshot(im, d, name, (0.025, 0.198, 0.652, 0.285), (657, 423), (1062, 153))
        place_screenshot(im, d, name, (0.055, 0.364, 0.582, 0.674), (657, 697), (1062, 393))
        detail = ("Ползунок меняет интервал.", "«Пауза» останавливает таймер.", "«Сброс» обнуляет поток.")
        event = "Ручной режим и автозапуск"
    elif state == 6 and local > 0.39:
        place_screenshot(im, d, name, (0.676, 0.064, 0.975, 0.175), (657, 502), (1020, 245))
        place_screenshot(im, d, name, (0.030, 0.815, 0.67, 0.936), (657, 784), (1020, 205))
    else:
        dx, dy, width, height = place_screenshot(im, d, name, crop, (657, 634), (1062, 573))
        if state == 0:
            for i, x in enumerate((0.105, 0.309)):
                shift = (local - i * .42) * 2.55
                if 0 < shift < 1:
                    cx, cy = dx + width * (x - crop[0]) / (crop[2] - crop[0]), dy + height * (0.486 - crop[1]) / (crop[3] - crop[1])
                    radius = 30 + 18 * ease(shift)
                    d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius),
                              outline=fade("#2264C6", 1 - shift, "#FDFEFF"), width=4)

    x = 1268 + round((1 - entry) * 12)
    label(d, (x, 389), "РАБОТА С ПРОГРАММОЙ", accent)
    text(d, (x, 446), title, 53, WHITE, "bold")
    lines(d, x, 540, detail, 34, MUTED, 48)
    box(d, (1268, 743, 1818, 813), WELL, fade(accent, 0.35, STROKE), 15)
    text(d, (1294, 765), event, 31, accent, "bold")
    for i in range(len(UI_STAGES)):
        x = 1268 + 79 * i
        d.rounded_rectangle((x, 915, x + 66, 921), radius=3, fill=STROKE)
        length = 66 if i < state else round(66 * local) if i == state else 0
        if length > 1:
            d.rounded_rectangle((x, 915, x + length, 921), radius=3,
                                fill=accent if i == state else EDGE)


def data(d, p, seconds):
    box(d, (100, 323, 771, 940), PANEL)
    box(d, (795, 323, 1820, 940), WELL)
    if p < 0.26:
        label(d, (136, 358), "МАТРИЦА  C[u][v]", BLUE)
        text(d, (136, 400), "Строка u → столбец v", 36, WHITE, "bold")
        matrix = ((0, 8, 0), (0, 0, 3), (0, 0, 0))
        focus = (0, 1) if p < 0.12 else (1, 2)
        for i in range(3):
            label(d, (297 + 107 * i, 488), str(i + 1))
            label(d, (216, 557 + 75 * i), str(i + 1))
        for row, values in enumerate(matrix):
            for col, n in enumerate(values):
                x, y = 265 + 107 * col, 535 + 75 * row
                active = (row, col) == focus
                box(d, (x, y, x + 90, y + 61), "#162C40" if active else WELL, BLUE if active else STROKE, 12)
                text(d, (x + 45, y + 31), str(n), 34, BLUE if active else WHITE, "mono", "mm")
        lines(d, 136, 799, ("0 — ребра нет.", "Активная часть — N × N."), 30, MUTED, 43)
    elif p < 0.50:
        label(d, (136, 358), "ПОИСК В ШИРИНУ", BLUE)
        text(d, (136, 409), "Очередь", 36, WHITE, "bold")
        visit = 0 if p < 0.34 else 1 if p < 0.41 else 2
        queued = ((1,), (2, 3), (3, 4, 5))[visit]
        for i, vertex in enumerate(queued):
            x = 136 + 123 * i
            box(d, (x, 490, x + 92, 562), WELL, BLUE if i == 0 else STROKE, 12)
            text(d, (x + 46, 526), str(vertex), 38, BLUE if i == 0 else WHITE, "mono", "mm")
        text(d, (136, 641), "Массив предков", 36, WHITE, "bold")
        values = (("1", "−1", "−1", "−1", "−1", "−1"),
                  ("1", "1", "1", "−1", "−1", "−1"),
                  ("1", "1", "1", "2", "2", "−1"))[visit]
        for i, value in enumerate(values):
            x = 136 + 92 * i
            box(d, (x, 718, x + 73, 788), WELL, STROKE, 12)
            text(d, (x + 36, 753), value, 31, MUTED if value == "−1" else BLUE, "mono", "mm")
            text(d, (x + 36, 812), str(i + 1), 23, MUTED, "mono", "mm")
        text(d, (136, 874), "−1 означает «вершина ещё не посещена».", 27, MUTED)
    else:
        label(d, (136, 358), "ОСТАТОЧНАЯ СЕТЬ", BLUE)
        text(d, (136, 409), "Прибавка  +1", 36, WHITE, "bold")
        for y, title, before, after, accent in (
            (511, "Прямой остаток  2 → 4", "1", "0", BLUE),
            (706, "Обратный остаток  4 → 2", "0", "1", AMBER),
        ):
            text(d, (136, y), title, 30, MUTED)
            box(d, (135, y + 61, 321, y + 130), WELL, STROKE, 12)
            box(d, (491, y + 61, 678, y + 130), WELL, accent, 12)
            text(d, (228, y + 95), before, 40, WHITE, "mono", "mm")
            text(d, (584, y + 95), after, 40, accent, "mono", "mm")
            arrow(d, (350, y + 95), (463, y + 95), accent, 4)

    if p < 0.26:
        label(d, (835, 358), "Graph.h · EdmondsKarp.h", BLUE)
        text(d, (835, 424), "Три матрицы в памяти", 42, WHITE, "bold")
        for i, (name, value, accent) in enumerate((
            ("capacityMatrix", "Исходная ёмкость", BLUE),
            ("residual", "Остаточная ёмкость", AMBER),
            ("flow", "Фактический поток", GREEN),
        )):
            y = 520 + 94 * i
            box(d, (835, y, 1778, y + 74), PANEL, STROKE, 12)
            text(d, (861, y + 21), name, 32, accent, "mono")
            text(d, (1220, y + 21), value, 31, WHITE)
        lines(d, 835, 829, ("Под каждую матрицу выделено 20 × 20 ячеек.",), 27)
        return

    label(d, (835, 358), "EdmondsKarp.cpp", BLUE)
    if p < 0.50:
        text(d, (835, 424), "Поиск увеличивающего пути", 42, WHITE, "bold")
        parts = (("int parent[Graph::MaxVertices];", BLUE),
                 ("if (!FindPath(parent))", WHITE),
                 ("{", MUTED),
                 ("    finished = true;", WHITE),
                 ("    return false;", AMBER),
                 ("}", MUTED))
        bottom = ("Номера вершин в коде начинаются с нуля.",)
        focus_line = 0 if p < 0.26 else 1
    else:
        text(d, (835, 424), "Обновление на участке пути", 42, WHITE, "bold")
        parts = (("int from = step.vertices[i];", WHITE),
                 ("int to = step.vertices[i + 1];", WHITE),
                 ("", MUTED),
                 ("residual[from][to] -= step.added;", BLUE),
                 ("residual[to][from] += step.added;", AMBER),
                 ("", MUTED))
        bottom = (("Прямой остаток уменьшается, обратный растёт.",)
                  if p < 0.76 else
                  ("Остаток и суммарный поток используют long long.",
                   "Сумма нескольких ёмкостей может превысить предел int."))
        focus_line = 3 if p < 0.63 else 4
    for i, (code, color) in enumerate(parts):
        y = 535 + 43 * i
        if i == focus_line:
            d.rounded_rectangle((824, y - 9, 1786, y + 36), radius=9, fill="#192B3C")
        text(d, (845, y), code, 32, color, "mono")
    lines(d, 835, 815, bottom, 27, MUTED, 40)


TESTS = (
    ("Один путь", "3"),
    ("Пути с общим ребром", "7"),
    ("Параллельные маршруты", "13"),
    ("Пути к стоку нет", "0"),
    ("Обратное остаточное ребро", "2"),
    ("Встречные исходные рёбра", "4"),
    ("Некорректный ввод", "отклонён"),
    ("20 вершин / попытка добавить 21-ю", "9 / отказ"),
    ("Сумма больше предела int", "4 294 967 294"),
)


def tests(d, p, seconds):
    box(d, (100, 321, 1294, 952), PANEL)
    box(d, (1340, 321, 1820, 952), WELL)
    label(d, (142, 354), "ПРОВЕРКА", MUTED)
    label(d, (1007, 354), "РЕЗУЛЬТАТ", MUTED)
    exact_count = sum(p >= mark for mark in (0.01, 0.09, 0.16, 0.23, 0.30, 0.50, 0.58, 0.66, 0.75))
    for i, (name, result) in enumerate(TESTS):
        y = 405 + 57 * i
        d.line((141, y - 8, 1253, y - 8), fill=STROKE, width=1)
        current = i < exact_count
        color = WHITE if current else "#7C90A8"
        text(d, (143, y + 7), name, 30, color)
        if current:
            text(d, (1008, y + 7), result, 30, GREEN, "bold")
        else:
            text(d, (1008, y + 7), "—", 30, EDGE)
    label(d, (1382, 367), "ТЕСТЫ АЛГОРИТМА", MUTED)
    text(d, (1377, 427), f"{exact_count} / 9", 107, GREEN, "bold")
    text(d, (1382, 580), "Debug x64", 34, WHITE if p > 0.75 else MUTED, "bold")
    text(d, (1382, 630), "Release x64", 34, WHITE if p > 0.75 else MUTED, "bold")
    if exact_count == 9:
        box(d, (1382, 727, 1776, 813), "#14302A", "#2B5548", 17)
        text(d, (1409, 755), "Все тесты прошли", 34, GREEN, "bold")
    text(d, (1382, 875), "AlgorithmTests.cpp", 26, MUTED, "mono")


def complexity(d, p, seconds):
    box(d, (100, 324, 961, 792), PANEL)
    box(d, (985, 324, 1820, 792), WELL)
    label(d, (137, 357), "СПИСКИ СМЕЖНОСТИ", BLUE)
    matrix_amount = ease((p - 0.42) / 0.07)
    label(d, (1022, 357), "МАТРИЦА В ЭТОЙ ПРОГРАММЕ", fade(GREEN, matrix_amount, WELL))
    text(d, (137, 420), "O(VE²)", 91, WHITE, "bold")
    text(d, (1022, 420), "O(V²)", 91, fade(WHITE, matrix_amount, WELL), "bold")
    lines(d, 137, 558, ("Полная оценка Эдмондса — Карпа.", "До O(VE) увеличений потока.",
                       "Обход рёбер за O(E) на поиск."), 32, MUTED, 49)
    lines(d, 1022, 558, ("Оценка одного поиска BFS.", "Для каждой посещённой вершины",
                        "просматривается строка матрицы."), 32, fade(MUTED, matrix_amount, WELL), 49)
    if p > 0.49:
        scanned = min(4, int((p - 0.49) * 22))
        for row in range(4):
            for col in range(5):
                x, y = 1559 + 43 * col, 427 + 28 * row
                selected = row < scanned
                d.rounded_rectangle((x, y, x + 32, y + 19), radius=3,
                                    fill=GREEN if selected else EDGE)
    if p < 0.35:
        label(d, (100, 848), "V — число вершин · E — число ориентированных рёбер")
    elif p < 0.75:
        label(d, (100, 848), "Короткие пути BFS ограничивают число повторных насыщений рёбер.", BLUE)
    else:
        label(d, (100, 848), "Каждый шаг прибавляет хотя бы 1 · сумма ограничена ёмкостями из источника.", GREEN)


NODES = ((227, 620), (457, 490), (457, 756), (736, 756), (736, 490), (975, 620))
FINAL_EDGES = ((0, 1), (0, 2), (1, 3), (1, 4), (2, 3), (3, 5), (4, 5))
FINAL_STATES = ((), (0, 2, 5), (0, 1, 3, 4, 5, 6))


def final_network(d, p, seconds):
    state = 0 if p < 0.24 else 1 if p < 0.34 else 2
    phase = ease((p - (0.34 if state == 2 else 0.24)) / 0.027)
    edges = FINAL_STATES[state]
    already_full = FINAL_STATES[max(0, state - 1)]
    for i, (a, b) in enumerate(FINAL_EDGES):
        full = i in edges
        ax, ay = NODES[a]
        bx, by = NODES[b]
        length = hypot(bx - ax, by - ay)
        dx, dy = (bx - ax) / length, (by - ay) / length
        start, end = (ax + dx * 40, ay + dy * 40), (bx - dx * 47, by - dy * 47)
        arrow(d, start, end, EDGE, 5, 17)
        if full:
            fraction = 1.0 if i in already_full else phase
            tip = (start[0] + (end[0] - start[0]) * fraction,
                   start[1] + (end[1] - start[1]) * fraction)
            if fraction > 0.1:
                arrow(d, start, tip, GREEN, 6, 18)
        if i == 2 and 0.34 <= p < 0.44:
            for segment in range(1, 10, 2):
                start_fraction, end_fraction = segment / 10, (segment + .65) / 10
                d.line(((start[0] + (end[0] - start[0]) * start_fraction,
                         start[1] + (end[1] - start[1]) * start_fraction),
                        (start[0] + (end[0] - start[0]) * end_fraction,
                         start[1] + (end[1] - start[1]) * end_fraction)),
                       fill=AMBER, width=5)
            arrow(d, (start[0] + dx * 22, start[1] + dy * 22), start, AMBER, 5, 15)
        if p > 0.10:
            x, y = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
            value = "1 / 1" if full else "0 / 1"
            box(d, (x - 37, y - 19, x + 37, y + 19), WELL, GREEN if full else STROKE, 8)
            text(d, (x, y), value, 21, GREEN if full else MUTED, "mono", "mm")
    for i, (x, y) in enumerate(NODES):
        d.ellipse((x - 37, y - 37, x + 37, y + 37), fill=PANEL,
                  outline=GREEN if i in (0, 5) else EDGE, width=4)
        text(d, (x, y), str(i + 1), 33, WHITE, "bold", "mm")


def conclusion(d, p, seconds):
    box(d, (100, 328, 1094, 894), WELL)
    label(d, (138, 367), "ДЕМОНСТРАЦИОННАЯ СЕТЬ", MUTED)
    final_network(d, p, seconds)
    state = 0 if p < 0.24 else 1 if p < 0.34 else 2
    label(d, (1162, 379), "МАКСИМАЛЬНЫЙ ПОТОК" if p >= 0.44 else "ТЕКУЩИЙ ПОТОК", GREEN)
    text(d, (1154, 418), str(state), 208, GREEN, "bold")
    message = (("Сеть и пропускные способности", "заданы в редакторе графа."),
               ("Первый путь отправляет", "одну единицу из источника."),
               ("Два ребра из источника", "пропускают по одной единице."))[state]
    if 0.34 <= p < 0.44:
        message = ("Остаточный переход 4 → 2", "отменяет поток на ребре 2 → 4.")
    lines(d, 1162, 685, message, 36, WHITE, 52)
    if p > 0.55:
        d.line((1162, 814, 1818, 814), fill=STROKE, width=2)
        end = ("Каждое увеличение можно", "проследить на графе и в журнале.")
        if p > 0.83:
            end = ("Курсовая работа", "«Максимальный поток в сети»")
        lines(d, 1162, 842, end, 30, MUTED, 43)


def draw(im, scene, p, seconds):
    d = ImageDraw.Draw(im)
    if scene == 10:
        architecture(d, p, seconds)
    elif scene == 11:
        app_demo(im, d, p)
    elif scene == 12:
        data(d, p, seconds)
    elif scene == 13:
        tests(d, p, seconds)
    elif scene == 14:
        complexity(d, p, seconds)
    elif scene == 15:
        conclusion(d, p, seconds)

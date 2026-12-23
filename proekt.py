import csv
import json
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict, Any, Tuple

# =====================================================================
# НАСТРОЙКИ ЦВЕТОВОЙ ПАЛИТРЫ И ШРИФТОВ
# =====================================================================

THEME = {
    "bg_main": "#FDF6F8",          # нежный пудрово-кремовый фон окна
    "bg_card": "#FFFFFF",          # фон карточек
    "header_bg": "#582C4D",        # глубокий сливово-лавандовый цвет шапки
    "header_fg": "#FFFFFF",        # белый текст заголовка
    "badge_bg": "#7A426B",         # фон плашки паттернов
    "badge_fg": "#FBCFE8",         # нежно-розовый текст плашки
    "text_primary": "#3B1C32",     # основной темно-сливовый текст
    "text_muted": "#7E5A75",       # приглушенный текст подписей
    "accent_rose": "#B50856",      # пыльная роза
    "accent_rose_hover": "#BE185D",
    "accent_lavender": "#634B9C",  # лаванда
    "accent_lavender_hover": "#7C3AED",
    "accent_peach": "#F59E0B",     # янтарь
    "btn_soft_bg": "#FCE7F3",      # мягкая пудровая кнопка
    "btn_soft_hover": "#FBCFE8",
    "table_head_bg": "#F5E6F0",    # заголовок таблицы
    "table_select_bg": "#FCE7F3",  # выделенная строка таблицы
    "status_bg": "#F3E8FF",        # нижняя строка состояния
    "font_main": "Century Gothic",
    "font_title": "Georgia"
}

# ==================================================
# 1. ПОДСИСТЕМА ТОВАРНЫХ СУЩНОСТЕЙ И ФАБРИКА ТОВАРОВ
# ==================================================

class Product(ABC):
    """Абстрактный базовый класс товара."""

    def __init__(self, product_id: str, name: str, price: float, cost_price: float = 0.0):
        self.id = product_id
        self.name = name
        self.price = price
        self.cost_price = cost_price

    @abstractmethod
    def get_details(self) -> str:
        pass

    @abstractmethod
    def get_category_name(self) -> str:
        pass

class FoodProduct(Product):
    """Класс-наследник: Продукты питания."""

    def __init__(self, product_id: str, name: str, price: float, expiration_date: str, cost_price: float = 0.0):
        super().__init__(product_id, name, price, cost_price)
        self.expiration_date = expiration_date

    def get_details(self) -> str:
        return f"Годен до: {self.expiration_date}"

    def get_category_name(self) -> str:
        return "Продукты питания"

class ClothingProduct(Product):
    """Класс-наследник: Одежда."""

    def __init__(self, product_id: str, name: str, price: float, size: str, season: str, cost_price: float = 0.0):
        super().__init__(product_id, name, price, cost_price)
        self.size = size
        self.season = season

    def get_details(self) -> str:
        return f"Размер: {self.size} | Сезон: {self.season}"

    def get_category_name(self) -> str:
        return "Одежда"

class ProductFactory:
    """Порождающий паттерн Factory для создания объектов товаров при парсинге."""

    @staticmethod
    def create_product(data: Dict[str, Any]) -> Product:
        category = str(data.get("category", "")).strip().lower()
        product_id = str(data["id"])
        name = str(data["name"])
        price = float(data["price"])
        cost_price = float(data.get("cost_price", price * 0.6))

        if category == "food":
            return FoodProduct(
                product_id=product_id,
                name=name,
                price=price,
                expiration_date=str(data.get("expiration_date", "Не указан")),
                cost_price=cost_price
            )
        elif category == "clothing":
            return ClothingProduct(
                product_id=product_id,
                name=name,
                price=price,
                size=str(data.get("size", "Universal")),
                season=str(data.get("season", "Всесезонный")),
                cost_price=cost_price
            )
        else:
            raise ValueError(f"Неизвестная категория товара: '{category}'")
# ===============================================
# 2. УЧЕТ ТРАНЗАКЦИЙ, ВАЛИДАЦИЯ И ЗАГРУЗКА ДАННЫХ
# ===============================================

class SaleRecord:
    """Запись о совершенной продаже."""

    def __init__(self, product: Product, quantity: int, sale_date: str):
        self.product = product
        self.quantity = quantity
        self.sale_date = sale_date

    def get_total(self) -> float:
        return self.product.price * self.quantity

class DataValidator:
    """Модуль валидации и предварительной обработки входных данных о продажах."""

    @staticmethod
    def validate_row(row: Dict[str, Any]) -> Tuple[bool, str]:
        required_fields = ["id", "category", "name", "price", "quantity", "sale_date"]
        for field in required_fields:
            if field not in row or str(row[field]).strip() == "":
                return False, f"Отсутствует обязательное поле '{field}'"

        try:
            price = float(row["price"])
            qty = int(row["quantity"])
            cost = float(row.get("cost_price", 0))
            if price <= 0 or qty <= 0 or cost < 0:
                return False, "Цена и количество должны быть больше 0"
        except ValueError:
            return False, "Некорректный числовой формат цены или количества"

        try:
            datetime.strptime(str(row["sale_date"]).strip(), "%Y-%m-%d")
        except ValueError:
            return False, f"Неверный формат даты '{row['sale_date']}' (ожидается ГГГГ-ММ-ДД)"

        return True, "OK"

class DataImporter:
    """Загрузчик данных (CSV / JSON) с поддержкой валидации и ProductFactory."""

    @staticmethod
    def _parse_rows(rows: List[Dict[str, Any]]) -> Tuple[List[SaleRecord], List[str]]:
        records: List[SaleRecord] = []
        errors: List[str] = []

        for idx, row in enumerate(rows, start=1):
            is_valid, msg = DataValidator.validate_row(row)
            if not is_valid:
                errors.append(f"Строка {idx}: {msg}")
                continue
            try:
                product = ProductFactory.create_product(row)
                records.append(SaleRecord(
                    product=product,
                    quantity=int(row["quantity"]),
                    sale_date=str(row["sale_date"]).strip()
                ))
            except Exception as e:
                errors.append(f"Строка {idx}: {e}")

        records.sort(key=lambda r: r.sale_date)
        return records, errors

    @classmethod
    def load_from_csv(cls, filepath: str) -> Tuple[List[SaleRecord], List[str]]:
        with open(filepath, mode="r", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        return cls._parse_rows(rows)

    @classmethod
    def load_from_json(cls, filepath: str) -> Tuple[List[SaleRecord], List[str]]:
        with open(filepath, mode="r", encoding="utf-8") as file:
            rows = json.load(file)
        return cls._parse_rows(rows)

# ============================================================
# 3. ПОВЕДЕНЧЕСКИЙ ПАТТЕРН STRATEGY: МЕТРИКИ И ПРОГНОЗИРОВАНИЕ
# ============================================================

class MetricsFormatter:
    """Изолированный класс форматирования числовых бизнес-метрик для UI и отчётов."""

    @staticmethod
    def format_currency(value: float) -> str:
        return f"{value:,.2f} ₽".replace(",", " ")

    @staticmethod
    def format_signed_currency(value: float, suffix: str = "") -> str:
        formatted = f"{value:+,.2f} ₽".replace(",", " ")
        return f"{formatted}{suffix}"

    @staticmethod
    def format_integer(value: int, unit: str = "шт.") -> str:
        return f"{value} {unit}"

    @staticmethod
    def format_percent(value: float) -> str:
        return f"{value:.1f} %"


class AnalyticsStrategy(ABC):
    """Абстрактный интерфейс стратегии анализа и прогнозирования."""

    @abstractmethod
    def calculate(self, sales_history: List[SaleRecord], params: Dict[str, Any]) -> Dict[str, Any]:
        pass


class RevenueStrategy(AnalyticsStrategy):
    """Стратегия 1: Расчет валовой выручки и среднего чека."""

    def calculate(self, sales_history: List[SaleRecord], params: Dict[str, Any]) -> Dict[str, Any]:
        total_revenue = sum(r.get_total() for r in sales_history)
        total_items = sum(r.quantity for r in sales_history)
        avg_order = total_revenue / len(sales_history) if sales_history else 0.0

        daily_series = self._aggregate_by_date(sales_history)
        return {
            "strategy_class": "RevenueStrategy",
            "title": "Анализ валовой выручки",
            "raw_values": {
                "total_revenue": total_revenue,
                "total_items": total_items,
                "avg_order": avg_order,
            },
            "metrics": [
                ("Общая валовая выручка:", MetricsFormatter.format_currency(total_revenue)),
                ("Всего продано единиц:", MetricsFormatter.format_integer(total_items)),
                ("Средняя сумма транзакции:", MetricsFormatter.format_currency(avg_order)),
            ],
            "series": daily_series,
            "forecast_point": None
        }

    @staticmethod
    def _aggregate_by_date(sales_history: List[SaleRecord]) -> List[Tuple[str, float]]:
        grouped: Dict[str, float] = {}
        for r in sales_history:
            grouped[r.sale_date] = grouped.get(r.sale_date, 0.0) + r.get_total()
        return sorted(grouped.items())


class NetProfitStrategy(AnalyticsStrategy):
    """Стратегия 2: Расчет чистой прибыли с учетом закупки и налоговой ставки."""

    def calculate(self, sales_history: List[SaleRecord], params: Dict[str, Any]) -> Dict[str, Any]:
        tax_rate = float(params.get("tax_rate", 6.0)) / 100.0
        total_revenue = sum(r.get_total() for r in sales_history)
        total_cost = sum(r.product.cost_price * r.quantity for r in sales_history)
        gross_profit = total_revenue - total_cost
        taxes = total_revenue * tax_rate
        net_profit = gross_profit - taxes
        margin = (net_profit / total_revenue * 100) if total_revenue > 0 else 0.0

        daily_profit: Dict[str, float] = {}
        for r in sales_history:
            rev = r.get_total()
            prof = (rev - r.product.cost_price * r.quantity) - (rev * tax_rate)
            daily_profit[r.sale_date] = daily_profit.get(r.sale_date, 0.0) + prof

        return {
            "strategy_class": "NetProfitStrategy",
            "title": f"Анализ чистой прибыли (налог {tax_rate * 100:.0f}%)",
            "raw_values": {
                "gross_profit": gross_profit,
                "net_profit": net_profit,
                "margin": margin,
            },
            "metrics": [
                ("Валовая прибыль (до налога):", MetricsFormatter.format_currency(gross_profit)),
                ("Чистая прибыль (после налога):", MetricsFormatter.format_currency(net_profit)),
                ("Чистая рентабельность:", MetricsFormatter.format_percent(margin)),
            ],
            "series": sorted(daily_profit.items()),
            "forecast_point": None
        }


class MovingAverageStrategy(AnalyticsStrategy):
    """Стратегия 3: Прогнозирование на следующий месяц методом скользящего среднего."""

    def calculate(self, sales_history: List[SaleRecord], params: Dict[str, Any]) -> Dict[str, Any]:
        series = RevenueStrategy._aggregate_by_date(sales_history)
        values = [val for _, val in series]
        window = min(int(params.get("ma_window", 3)), len(values)) if values else 1

        forecast_day = sum(values[-window:]) / window if values else 0.0
        forecast_month = forecast_day * 30
        current_total = sum(values)

        return {
            "strategy_class": "MovingAverageStrategy",
            "title": f"Прогноз: Скользящее среднее (окно k={window})",
            "raw_values": {
                "current_total": current_total,
                "forecast_day": forecast_day,
                "forecast_month": forecast_month,
            },
            "metrics": [
                ("Текущая выручка за период:", MetricsFormatter.format_currency(current_total)),
                ("Среднедневной прогноз:", f"{MetricsFormatter.format_currency(forecast_day)}/день"),
                ("Прогноз на след. месяц (30 дн.):", MetricsFormatter.format_currency(forecast_month)),
            ],
            "series": series,
            "forecast_point": ("Прогноз", forecast_day)
        }


class ExponentialSmoothingStrategy(AnalyticsStrategy):
    """Стратегия 4: Прогнозирование методом экспоненциального сглаживания."""

    def calculate(self, sales_history: List[SaleRecord], params: Dict[str, Any]) -> Dict[str, Any]:
        series = RevenueStrategy._aggregate_by_date(sales_history)
        values = [val for _, val in series]
        alpha = float(params.get("alpha", 0.5))

        if not values:
            forecast_day = 0.0
        else:
            s = values[0]
            for val in values[1:]:
                s = alpha * val + (1 - alpha) * s
            forecast_day = s

        forecast_month = forecast_day * 30
        current_total = sum(values)

        return {
            "strategy_class": "ExponentialSmoothingStrategy",
            "title": f"Прогноз: Экспоненциальное сглаживание (α={alpha:.2f})",
            "raw_values": {
                "current_total": current_total,
                "forecast_day": forecast_day,
                "forecast_month": forecast_month,
            },
            "metrics": [
                ("Текущая выручка за период:", MetricsFormatter.format_currency(current_total)),
                ("Сглаженный прогноз (день):", f"{MetricsFormatter.format_currency(forecast_day)}/день"),
                ("Прогноз на след. месяц (30 дн.):", MetricsFormatter.format_currency(forecast_month)),
            ],
            "series": series,
            "forecast_point": ("Прогноз", forecast_day)
        }


class LinearRegressionStrategy(AnalyticsStrategy):
    """Стратегия 5: Прогнозирование методом линейной регрессии (МНК)."""

    def calculate(self, sales_history: List[SaleRecord], params: Dict[str, Any]) -> Dict[str, Any]:
        series = RevenueStrategy._aggregate_by_date(sales_history)
        values = [val for _, val in series]
        n = len(values)

        if n == 0:
            forecast_day = 0.0
            slope = 0.0
        elif n == 1:
            forecast_day = values[0]
            slope = 0.0
        else:
            x = list(range(1, n + 1))
            mean_x = sum(x) / n
            mean_y = sum(values) / n
            num = sum((x[i] - mean_x) * (values[i] - mean_y) for i in range(n))
            den = sum((x[i] - mean_x) ** 2 for i in range(n))
            slope = num / den if den != 0 else 0.0
            intercept = mean_y - slope * mean_x
            forecast_day = max(0.0, intercept + slope * (n + 1))

        forecast_month = forecast_day * 30
        trend_label = "Рост (+)" if slope > 0 else ("Снижение (-)" if slope < 0 else "Стабильно")

        return {
            "strategy_class": "LinearRegressionStrategy",
            "title": "Прогноз: Линейная регрессия (тренд)",
            "raw_values": {
                "slope": slope,
                "forecast_day": forecast_day,
                "forecast_month": forecast_month,
            },
            "metrics": [
                ("Коэффициент тренда (наклон):", MetricsFormatter.format_signed_currency(slope, f"/день ({trend_label})")),
                ("Прогноз на след. точку:", f"{MetricsFormatter.format_currency(forecast_day)}/день"),
                ("Прогноз на след. месяц (30 дн.):", MetricsFormatter.format_currency(forecast_month)),
            ],
            "series": series,
            "forecast_point": ("Прогноз", forecast_day)
        }

# ===================================================
# 4. ФАБРИКА СТРАТЕГИЙ, КОНТЕКСТ И ГЕНЕРАТОР ОТЧЁТОВ
# ===================================================

class StrategyFactory:
    """Порождающий паттерн Factory для создания объектов стратегий без изменения клиентского кода."""

    _strategies = {
        "revenue": RevenueStrategy,
        "profit": NetProfitStrategy,
        "ma": MovingAverageStrategy,
        "exp": ExponentialSmoothingStrategy,
        "reg": LinearRegressionStrategy,
    }

    @classmethod
    def create_strategy(cls, strategy_key: str) -> AnalyticsStrategy:
        strategy_cls = cls._strategies.get(strategy_key)
        if not strategy_cls:
            raise ValueError(f"Неизвестный тип стратегии: {strategy_key}")
        return strategy_cls()

class TextReportGenerator:
    """Класс формирования структурированного текстового отчёта."""

    @staticmethod
    def build_report(records: List[SaleRecord], analysis_result: Dict[str, Any]) -> str:
        lines = [
            "=" * 64,
            "ОТЧЁТ МОДУЛЯ АНАЛИЗА И ПРОГНОЗИРОВАНИЯ ПРОДАЖ",
            f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
            f"Использованный алгоритм (Strategy): {analysis_result['strategy_class']}",
            "=" * 64,
            f"\nРЕЗУЛЬТАТЫ РАСЧЁТА ({analysis_result['title']}):"
        ]
        for label, val in analysis_result["metrics"]:
            lines.append(f"  * {label} {val}")

        lines.append("\nДЕТАЛИЗАЦИЯ ТРАНЗАКЦИЙ:")
        for r in records:
            lines.append(
                f"  - [{r.sale_date}] {r.product.name} ({r.product.get_category_name()}): "
                f"{r.quantity} шт. x {r.product.price:.2f} ₽ = {r.get_total():.2f} ₽ | {r.product.get_details()}"
            )
        lines.append("=" * 64)
        return "\n".join(lines)

class AnalyticsContext:
    """Контекст аналитики: хранит данные и делегирует вычисления активной стратегии."""

    def __init__(self, strategy: AnalyticsStrategy, sales_history: List[SaleRecord] = None):
        self.strategy = strategy
        self.sales_history = sales_history if sales_history is not None else []

    def set_strategy(self, strategy: AnalyticsStrategy) -> None:
        self.strategy = strategy

    def set_sales_history(self, sales_history: List[SaleRecord]) -> None:
        self.sales_history = sales_history

    def execute_analysis(self, params: Dict[str, Any]) -> Dict[str, Any]:
        return self.strategy.calculate(self.sales_history, params)
# =====================================
# 5. ГРАФИЧЕСКИЙ ИНТЕРФЕЙС ПРИЛОЖЕНИЯ
# =====================================

class SalesAnalyticsApp:
    """Графическое десктопное приложение модуля анализа и прогнозирования продаж."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("RetailAnalytics — Модуль анализа и прогнозирования продаж (ООП)")
        self.root.geometry("1160x730")
        self.root.minsize(1060, 670)
        self.root.configure(bg=THEME["bg_main"])

        self.context = AnalyticsContext(strategy=StrategyFactory.create_strategy("revenue"))
        self.strategy_var = tk.StringVar(value="revenue")
        self.tax_var = tk.StringVar(value="6")
        self.window_var = tk.StringVar(value="3")
        self.alpha_var = tk.StringVar(value="0.5")
        self.last_result: Dict[str, Any] = {}

        self._create_sample_files()
        self._setup_styles()
        self._build_ui()

    def _create_sample_files(self) -> None:
        """Автогенерация демонстрационных выгрузок CSV и JSON."""
        sample_data = [
            {"id": "101", "category": "food", "name": "Молоко 3.2%", "price": 95.0, "cost_price": 60.0,
             "expiration_date": "2026-12-15", "size": "", "season": "", "quantity": 110, "sale_date": "2026-12-01"},
            {"id": "201", "category": "clothing", "name": "Куртка зимняя", "price": 8900.0, "cost_price": 4800.0,
             "expiration_date": "", "size": "L", "season": "Зима", "quantity": 4, "sale_date": "2026-12-01"},
            {"id": "102", "category": "food", "name": "Сыр Российский", "price": 680.0, "cost_price": 430.0,
             "expiration_date": "2027-01-20", "size": "", "season": "", "quantity": 35, "sale_date": "2026-12-02"},
            {"id": "202", "category": "clothing", "name": "Свитер шерстяной", "price": 3400.0, "cost_price": 1700.0,
             "expiration_date": "", "size": "M", "season": "Зима", "quantity": 9, "sale_date": "2026-12-02"},
            {"id": "103", "category": "food", "name": "Кофе зерновой 1кг", "price": 1450.0, "cost_price": 920.0,
             "expiration_date": "2027-06-10", "size": "", "season": "", "quantity": 22, "sale_date": "2026-12-03"},
            {"id": "201", "category": "clothing", "name": "Куртка зимняя", "price": 8900.0, "cost_price": 4800.0,
             "expiration_date": "", "size": "XL", "season": "Зима", "quantity": 5, "sale_date": "2026-12-04"},
            {"id": "202", "category": "clothing", "name": "Свитер шерстяной", "price": 3400.0, "cost_price": 1700.0,
             "expiration_date": "", "size": "S", "season": "Зима", "quantity": 18, "sale_date": "2026-12-05"},
        ]

        if not os.path.exists("sales_data.csv"):
            with open("sales_data.csv", mode="w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(sample_data[0].keys()))
                writer.writeheader()
                writer.writerows(sample_data)

        if not os.path.exists("sales_data.json"):
            with open("sales_data.json", mode="w", encoding="utf-8") as f:
                json.dump(sample_data, f, ensure_ascii=False, indent=4)

    def _setup_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        f_main = THEME["font_main"]

        style.configure("Treeview",
                        background=THEME["bg_card"],
                        foreground=THEME["text_primary"],
                        rowheight=28,
                        fieldbackground=THEME["bg_card"],
                        font=(f_main, 9))
        style.configure("Treeview.Heading",
                        background=THEME["table_head_bg"],
                        foreground=THEME["text_primary"],
                        font=(f_main, 9, "bold"))
        style.map("Treeview",
                  background=[("selected", THEME["table_select_bg"])],
                  foreground=[("selected", THEME["accent_rose_hover"])])

    def _build_ui(self) -> None:
        f_main = THEME["font_main"]
        f_title = THEME["font_title"]

        header = tk.Frame(self.root, bg=THEME["header_bg"], height=68)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        tk.Label(
            header,
            text="Модуль анализа и прогнозирования продаж розничного предприятия",
            bg=THEME["header_bg"], fg=THEME["header_fg"], font=(f_title, 15, "bold")
        ).pack(side=tk.LEFT, padx=22, pady=15)


        top_controls = tk.Frame(self.root, bg=THEME["bg_main"])
        top_controls.pack(fill=tk.X, padx=22, pady=12)

        import_box = tk.LabelFrame(
            top_controls, text=" 1. Источник данных и экспорт отчёта ",
            bg=THEME["bg_card"], fg=THEME["text_primary"], font=(f_main, 9, "bold"), padx=12, pady=8
        )
        import_box.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 10))
        btn_cfg = {"font": (f_main, 9, "bold"), "cursor": "hand2", "bd": 0, "padx": 10, "pady": 6}

        tk.Button(
            import_box, text="CSV (демо)", bg=THEME["accent_rose"], fg="#FFFFFF",
            activebackground=THEME["accent_rose_hover"], activeforeground="#FFFFFF",
            command=lambda: self._load_data("sales_data.csv", "csv"), **btn_cfg
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            import_box, text="JSON (демо)", bg=THEME["accent_lavender"], fg="#FFFFFF",
            activebackground=THEME["accent_lavender_hover"], activeforeground="#FFFFFF",
            command=lambda: self._load_data("sales_data.json", "json"), **btn_cfg
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            import_box, text="Открыть файл...", bg=THEME["btn_soft_bg"], fg=THEME["text_primary"],
            activebackground=THEME["btn_soft_hover"],
            command=self._open_custom_file, **btn_cfg
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            import_box, text="Сохранить отчёт", bg=THEME["accent_peach"], fg="#FFFFFF",
            activebackground="#D97706", activeforeground="#FFFFFF",
            command=self._save_report, **btn_cfg
        ).pack(side=tk.LEFT)

        strategy_box = tk.LabelFrame(
            top_controls, text=" 2. Выбор стратегии и параметров ",
            bg=THEME["bg_card"], fg=THEME["text_primary"], font=(f_main, 9, "bold"), padx=12, pady=8
        )
        strategy_box.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        row1 = tk.Frame(strategy_box, bg=THEME["bg_card"])
        row1.pack(fill=tk.X)

        strategies = [
            ("Выручка", "revenue"),
            ("Чистая прибыль", "profit"),
            ("Скольз. среднее", "ma"),
            ("Эксп. сглаживание", "exp"),
            ("Линейная регрессия", "reg")
        ]
        for text, val in strategies:
            tk.Radiobutton(
                row1, text=text, variable=self.strategy_var, value=val,
                bg=THEME["bg_card"], fg=THEME["text_primary"], selectcolor=THEME["btn_soft_bg"],
                activebackground=THEME["bg_card"], font=(f_main, 9), cursor="hand2",
                command=self._on_strategy_change
            ).pack(side=tk.LEFT, padx=5)

        row2 = tk.Frame(strategy_box, bg=THEME["bg_card"])
        row2.pack(fill=tk.X, pady=(6, 0))

        tk.Label(row2, text="Налог (%):", bg=THEME["bg_card"], fg=THEME["text_muted"], font=(f_main, 8)).pack(side=tk.LEFT)
        tk.Entry(row2, textvariable=self.tax_var, width=4, font=(f_main, 8)).pack(side=tk.LEFT, padx=(3, 12))

        tk.Label(row2, text="Окно MA (k):", bg=THEME["bg_card"], fg=THEME["text_muted"], font=(f_main, 8)).pack(side=tk.LEFT)
        tk.Entry(row2, textvariable=self.window_var, width=4, font=(f_main, 8)).pack(side=tk.LEFT, padx=(3, 12))

        tk.Label(row2, text="Коэф. α (0.1–0.9):", bg=THEME["bg_card"], fg=THEME["text_muted"], font=(f_main, 8)).pack(side=tk.LEFT)
        tk.Entry(row2, textvariable=self.alpha_var, width=5, font=(f_main, 8)).pack(side=tk.LEFT, padx=(3, 12))

        tk.Button(
            row2, text="Пересчитать", bg=THEME["btn_soft_bg"], fg=THEME["text_primary"],
            font=(f_main, 8, "bold"), bd=0, padx=10, pady=2, cursor="hand2",
            command=self._update_analytics
        ).pack(side=tk.RIGHT)

        table_frame = tk.LabelFrame(
            self.root, text=" Валидированные транзакции продаж ",
            bg=THEME["bg_card"], fg=THEME["text_primary"], font=(f_main, 9, "bold"), padx=10, pady=8
        )
        table_frame.pack(fill=tk.BOTH, expand=True, padx=22, pady=(0, 12))

        columns = ("id", "category", "name", "price", "cost", "qty", "total", "date", "details")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=7)

        headers = {
            "id": ("ID", 45),
            "category": ("Категория", 135),
            "name": ("Наименование товара", 180),
            "price": ("Цена, ₽", 80),
            "cost": ("Закуп, ₽", 80),
            "qty": ("Кол-во", 60),
            "total": ("Сумма, ₽", 95),
            "date": ("Дата", 95),
            "details": ("Свойства подкласса (полиморфизм)", 240)
        }
        for col, (title, width) in headers.items():
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor=tk.CENTER if col in ("id", "price", "cost", "qty", "total", "date") else tk.W)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        bottom_frame = tk.Frame(self.root, bg=THEME["bg_main"], height=230)
        bottom_frame.pack(fill=tk.X, padx=22, pady=(0, 12))
        bottom_frame.pack_propagate(False)

        self.report_frame = tk.LabelFrame(
            bottom_frame, text=" Результаты расчёта бизнес-метрик и прогноза ",
            bg=THEME["bg_card"], fg=THEME["text_primary"], font=(f_main, 9, "bold"), padx=15, pady=10
        )
        self.report_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        self.report_title_lbl = tk.Label(
            self.report_frame, text="Данные не загружены",
            bg=THEME["bg_card"], fg=THEME["accent_rose"], font=(f_main, 11, "bold"), anchor=tk.W
        )
        self.report_title_lbl.pack(fill=tk.X, pady=(0, 4))

        self.strategy_badge_lbl = tk.Label(
            self.report_frame, text="Активный класс: RevenueStrategy",
            bg=THEME["btn_soft_bg"], fg=THEME["text_muted"], font=("Consolas", 9), anchor=tk.W, padx=8, pady=3
        )
        self.strategy_badge_lbl.pack(fill=tk.X, pady=(0, 10))

        self.metrics_container = tk.Frame(self.report_frame, bg=THEME["bg_card"])
        self.metrics_container.pack(fill=tk.BOTH, expand=True)

        chart_frame = tk.LabelFrame(
            bottom_frame, text=" График динамики продаж и прогноза ",
            bg=THEME["bg_card"], fg=THEME["text_primary"], font=(f_main, 9, "bold"), padx=10, pady=8
        )
        chart_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))

        self.canvas = tk.Canvas(chart_frame, bg=THEME["bg_card"], highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.status_var = tk.StringVar(value="Готов к работе. Загрузите файл CSV или JSON для запуска анализа.")
        status_bar = tk.Label(
            self.root, textvariable=self.status_var, bg=THEME["status_bg"], fg=THEME["text_primary"],
            font=(f_main, 9), anchor=tk.W, padx=22, pady=5
        )
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

    def _get_params(self) -> Dict[str, Any]:
        try:
            tax = float(self.tax_var.get().replace(",", "."))
            window = max(1, int(self.window_var.get()))
            alpha = min(0.99, max(0.01, float(self.alpha_var.get().replace(",", "."))))
        except ValueError:
            tax, window, alpha = 6.0, 3, 0.5
        return {"tax_rate": tax, "ma_window": window, "alpha": alpha}

    def _load_data(self, filepath: str, fmt: str) -> None:
        try:
            if fmt == "csv":
                records, errors = DataImporter.load_from_csv(filepath)
            else:
                records, errors = DataImporter.load_from_json(filepath)

            if not records:
                messagebox.showwarning("Валидация данных", "Файл не содержит корректных записей о продажах.")
                return

            self.context.set_sales_history(records)
            self._populate_table(records)
            self._update_analytics()

            warn_text = f" (отклонено строк при валидации: {len(errors)})" if errors else ""
            self.status_var.set(f"Загружено транзакций: {len(records)} из «{os.path.basename(filepath)}»{warn_text}.")
        except Exception as e:
            messagebox.showerror("Ошибка импорта", f"Не удалось прочитать файл:\n{e}")

    def _open_custom_file(self) -> None:
        filepath = filedialog.askopenfilename(
            title="Выберите файл выгрузки продаж",
            filetypes=[("CSV и JSON файлы", "*.csv *.json"), ("CSV файлы", "*.csv"), ("JSON файлы", "*.json")]
        )
        if not filepath:
            return
        ext = os.path.splitext(filepath)[1].lower()
        self._load_data(filepath, "csv" if ext == ".csv" else "json")

    def _populate_table(self, records: List[SaleRecord]) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)

        for rec in records:
            p = rec.product
            self.tree.insert("", tk.END, values=(
                p.id,
                p.get_category_name(),
                p.name,
                f"{p.price:.2f}",
                f"{p.cost_price:.2f}",
                rec.quantity,
                f"{rec.get_total():.2f}",
                rec.sale_date,
                p.get_details()
            ))
    def _on_strategy_change(self) -> None:
        strategy = StrategyFactory.create_strategy(self.strategy_var.get())
        self.context.set_strategy(strategy)
        if self.context.sales_history:
            self._update_analytics()
            self.status_var.set(f"StrategyFactory создала стратегию: {strategy.__class__.__name__}")

    def _update_analytics(self) -> None:
        if not self.context.sales_history:
            return

        result = self.context.execute_analysis(self._get_params())
        self.last_result = result
        self.report_title_lbl.config(text=result["title"])
        self.strategy_badge_lbl.config(text=f"Активный класс: {result['strategy_class']}")

        for widget in self.metrics_container.winfo_children():
            widget.destroy()

        f_main = THEME["font_main"]
        for label_text, val_text in result["metrics"]:
            row = tk.Frame(self.metrics_container, bg=THEME["bg_card"])
            row.pack(fill=tk.X, pady=3)
            tk.Label(row, text=label_text, bg=THEME["bg_card"], fg=THEME["text_muted"], font=(f_main, 9)).pack(side=tk.LEFT)
            tk.Label(row, text=val_text, bg=THEME["bg_card"], fg=THEME["text_primary"], font=(f_main, 9, "bold")).pack(side=tk.RIGHT)

        self._draw_chart(result["series"], result["forecast_point"])

    def _draw_chart(self, series: List[Tuple[str, float]], forecast_point: Any) -> None:
        self.canvas.delete("all")
        self.root.update_idletasks()
        f_main = THEME["font_main"]

        bars = [(dt[5:], val, THEME["accent_lavender"]) for dt, val in series]
        if forecast_point:
            bars.append((forecast_point[0], forecast_point[1], THEME["accent_rose"]))

        if not bars:
            return

        w = self.canvas.winfo_width() or 480
        h = self.canvas.winfo_height() or 165
        max_val = max((b[1] for b in bars), default=1) or 1

        pad_x = 28
        pad_top = 24
        pad_bottom = 28
        chart_h = h - pad_top - pad_bottom
        area_w = (w - 2 * pad_x) / len(bars)
        bar_w = min(52, area_w * 0.58)

        self.canvas.create_line(pad_x - 8, h - pad_bottom, w - pad_x + 8, h - pad_bottom, fill="#E9D5DF", width=1)

        for idx, (label, val, color) in enumerate(bars):
            cx = pad_x + idx * area_w + area_w / 2
            bh = (max(0.0, val) / max_val) * chart_h
            x1, y1 = cx - bar_w / 2, h - pad_bottom - bh
            x2, y2 = cx + bar_w / 2, h - pad_bottom

            self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="")
            self.canvas.create_text(
                cx, y1 - 9, text=f"{val:,.0f}".replace(",", " "),
                fill=THEME["text_primary"], font=(f_main, 8, "bold")
            )
            self.canvas.create_text(
                cx, h - pad_bottom + 13, text=label,
                fill=THEME["text_muted"], font=(f_main, 8)
            )

    def _save_report(self) -> None:
        if not self.context.sales_history or not self.last_result:
            messagebox.showinfo("Сохранение отчёта", "Сначала загрузите данные и выполните расчёт.")
            return

        filepath = filedialog.asksaveasfilename(
            title="Сохранить текстовый отчёт",
            defaultextension=".txt",
            initialfile="sales_analytics_report.txt",
            filetypes=[("Текстовый файл", "*.txt")]
        )
        if not filepath:
            return

        report_text = TextReportGenerator.build_report(self.context.sales_history, self.last_result)
        with open(filepath, mode="w", encoding="utf-8") as f:
            f.write(report_text)

        chart_path = os.path.splitext(filepath)[0] + "_chart.eps"
        self.canvas.postscript(file=chart_path, colormode="color")
        self.status_var.set(f"Отчёт сохранён в «{os.path.basename(filepath)}», график — в «{os.path.basename(chart_path)}».")
        messagebox.showinfo("Успешно", f"Отчёт и график успешно сохранены:\n• {filepath}\n• {chart_path}")

if __name__ == "__main__":
    root = tk.Tk()
    app = SalesAnalyticsApp(root)
    root.mainloop()



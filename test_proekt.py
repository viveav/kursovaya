import unittest
from proekt import (
    FoodProduct,
    ClothingProduct,
    SaleRecord,
    ProductFactory,
    StrategyFactory,
    DataValidator,
    AnalyticsContext,
    MetricsFormatter,
)


class TestRetailAnalyticsModule(unittest.TestCase):
    """Комплекс модульных тестов для проверки ядра модуля анализа продаж."""

    def setUp(self):
        #Подготовка контрольного набора из 7 транзакций за 5 торговых дней.
        self.raw_rows = [
            {"id": "101", "category": "food", "name": "Молоко 3.2%", "price": 95.0, "cost_price": 60.0,
             "expiration_date": "2026-12-15", "quantity": 110, "sale_date": "2026-12-01"},
            {"id": "201", "category": "clothing", "name": "Куртка зимняя", "price": 8900.0, "cost_price": 4800.0,
             "size": "L", "season": "Зима", "quantity": 4, "sale_date": "2026-12-01"},
            {"id": "102", "category": "food", "name": "Сыр Российский", "price": 680.0, "cost_price": 430.0,
             "expiration_date": "2027-01-20", "quantity": 35, "sale_date": "2026-12-02"},
            {"id": "202", "category": "clothing", "name": "Свитер шерстяной", "price": 3400.0, "cost_price": 1700.0,
             "size": "M", "season": "Зима", "quantity": 9, "sale_date": "2026-12-02"},
            {"id": "103", "category": "food", "name": "Кофе зерновой 1кг", "price": 1450.0, "cost_price": 920.0,
             "expiration_date": "2027-06-10", "quantity": 22, "sale_date": "2026-12-03"},
            {"id": "201", "category": "clothing", "name": "Куртка зимняя", "price": 8900.0, "cost_price": 4800.0,
             "size": "XL", "season": "Зима", "quantity": 5, "sale_date": "2026-12-04"},
            {"id": "202", "category": "clothing", "name": "Свитер шерстяной", "price": 3400.0, "cost_price": 1700.0,
             "size": "S", "season": "Зима", "quantity": 18, "sale_date": "2026-12-05"},
        ]

        self.sales_history = []
        for row in self.raw_rows:
            product = ProductFactory.create_product(row)
            self.sales_history.append(
                SaleRecord(product=product, quantity=int(row["quantity"]), sale_date=row["sale_date"])
            )

        self.context = AnalyticsContext(
            strategy=StrategyFactory.create_strategy("revenue"),
            sales_history=self.sales_history
        )

    def test_product_factory_and_polymorphism(self):
       #Тест 1: Проверка создания подклассов через ProductFactory и полиморфизма get_details().
        food_item = self.sales_history[0].product
        cloth_item = self.sales_history[1].product

        self.assertIsInstance(food_item, FoodProduct)
        self.assertIn("2026-12-15", food_item.get_details())

        self.assertIsInstance(cloth_item, ClothingProduct)
        self.assertIn("L", cloth_item.get_details())
        self.assertIn("Зима", cloth_item.get_details())

    def test_strategy_factory(self):
        #Тест 2: Проверка создания стратегий через StrategyFactory и обработки неверного ключа.
        strategy = StrategyFactory.create_strategy("profit")
        self.assertEqual(strategy.__class__.__name__, "NetProfitStrategy")

        with self.assertRaises(ValueError):
            StrategyFactory.create_strategy("unknown_strategy")

    def test_data_validator(self):
        #Тест 3: Проверка отклонения некорректных данных модулем DataValidator.
        bad_price = {"id": "999", "category": "food", "name": "Тест", "price": -50, "quantity": 2, "sale_date": "2026-12-01"}
        bad_date = {"id": "999", "category": "food", "name": "Тест", "price": 100, "quantity": 2, "sale_date": "01.12.2026"}
        missing_field = {"id": "999", "category": "food", "price": 100}

        self.assertFalse(DataValidator.validate_row(bad_price)[0])
        self.assertFalse(DataValidator.validate_row(bad_date)[0])
        self.assertFalse(DataValidator.validate_row(missing_field)[0])

    def test_revenue_strategy(self):
        #Тест 4: Числовая проверка расчёта валовой выручки, объёма и среднего чека (RevenueStrategy).
        self.context.set_strategy(StrategyFactory.create_strategy("revenue"))
        res = self.context.execute_analysis({})
        raw = res["raw_values"]

        self.assertAlmostEqual(raw["total_revenue"], 238050.00, places=2)
        self.assertEqual(raw["total_items"], 203)
        self.assertAlmostEqual(raw["avg_order"], 34007.14, places=2)

    def test_net_profit_strategy(self):
        #Тест 5: Числовая проверка расчёта чистой прибыли и рентабельности при ставке 6% (NetProfitStrategy).
        self.context.set_strategy(StrategyFactory.create_strategy("profit"))
        res = self.context.execute_analysis({"tax_rate": 6.0})
        raw = res["raw_values"]

        self.assertAlmostEqual(raw["gross_profit"], 107060.00, places=2)
        self.assertAlmostEqual(raw["net_profit"], 92777.00, places=2)
        self.assertAlmostEqual(raw["margin"], 38.97, places=2)

    def test_forecast_strategies(self):
        #Тест 6: Числовая проверка стратегий прогнозирования (MA, ExpSmoothing, LinearRegression).
        # 1. Скользящее среднее (k = 3)
        self.context.set_strategy(StrategyFactory.create_strategy("ma"))
        ma_raw = self.context.execute_analysis({"ma_window": 3})["raw_values"]
        self.assertAlmostEqual(ma_raw["forecast_day"], 45866.67, places=2)
        self.assertAlmostEqual(ma_raw["forecast_month"], 1376000.00, places=2)

        # 2. Экспоненциальное сглаживание (alpha = 0.5)
        self.context.set_strategy(StrategyFactory.create_strategy("exp"))
        es_raw = self.context.execute_analysis({"alpha": 0.5})["raw_values"]
        self.assertAlmostEqual(es_raw["forecast_day"], 51990.625, places=3)
        self.assertAlmostEqual(es_raw["forecast_month"], 1559718.75, places=2)

        # 3. Линейная регрессия (МНК)
        self.context.set_strategy(StrategyFactory.create_strategy("reg"))
        lr_raw = self.context.execute_analysis({})["raw_values"]
        self.assertAlmostEqual(lr_raw["slope"], 2040.00, places=2)
        self.assertAlmostEqual(lr_raw["forecast_day"], 53730.00, places=2)
        self.assertAlmostEqual(lr_raw["forecast_month"], 1611900.00, places=2)

    def test_metrics_formatter(self):
        #Тест 7: Изолированная проверка логики форматирования строк для UI и отчётов.
        self.assertEqual(MetricsFormatter.format_currency(238050.0), "238 050.00 ₽")
        self.assertEqual(MetricsFormatter.format_signed_currency(2040.0, "/день"), "+2 040.00 ₽/день")
        self.assertEqual(MetricsFormatter.format_integer(203), "203 шт.")
        self.assertEqual(MetricsFormatter.format_percent(38.97), "39.0 %")


if __name__ == "__main__":
    unittest.main(verbosity=2)

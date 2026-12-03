import unittest
import sqlite3
import os
import sys

# Добавляем родительскую папку в путь, чтобы импортировать finance.py
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from finance import Ledger


class TestLedger(unittest.TestCase):
    def setUp(self):
        self.ledger = Ledger(':memory:')  # Используем базу в памяти для тестов

    def test_add_and_summary(self):
        self.ledger.add_operation('2026-05-01', 'income', 'Зарплата', 100000, 'Аванс')  # 1000 руб
        self.ledger.add_operation('2026-05-02', 'expense', 'Еда', 1500, 'Обед')  # 15 руб

        income, expense, balance, categories = self.ledger.get_monthly_summary('2026-05')

        self.assertEqual(income, 100000)
        self.assertEqual(expense, 1500)
        self.assertEqual(balance, 98500)
        self.assertEqual(categories['Еда'], 1500)

    def test_money_precision(self):
        # NFR1: 0,10 + 0,20 = 0,30
        self.ledger.add_operation('2026-05-01', 'expense', 'Тест', 10, '')
        self.ledger.add_operation('2026-05-01', 'expense', 'Тест', 20, '')
        _, expense, _, _ = self.ledger.get_monthly_summary('2026-05')
        self.assertEqual(expense, 30)  # 30 копеек


if __name__ == '__main__':
    unittest.main()
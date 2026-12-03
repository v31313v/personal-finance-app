import sqlite3
import json
import html
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
import secrets

DB_NAME = 'finance.db'
CSRF_TOKEN = secrets.token_hex(16)


class Ledger:
    def __init__(self, db_name=DB_NAME):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day TEXT,
                kind TEXT,
                category TEXT,
                amount INTEGER,
                note TEXT
            )
        ''')
        self.conn.commit()

    def add_operation(self, day, kind, category, amount, note):
        self.cursor.execute(
            'INSERT INTO operations (day, kind, category, amount, note) VALUES (?, ?, ?, ?, ?)',
            (day, kind, category, amount, note)
        )
        self.conn.commit()

    def get_monthly_summary(self, month_str):
        self.cursor.execute('SELECT kind, amount FROM operations WHERE day LIKE ?', (f'{month_str}%',))
        rows = self.cursor.fetchall()

        income = sum(r[1] for r in rows if r[0] == 'income')
        expense = sum(r[1] for r in rows if r[0] == 'expense')
        balance = income - expense

        self.cursor.execute(
            'SELECT category, SUM(amount) FROM operations WHERE kind="expense" AND day LIKE ? GROUP BY category',
            (f'{month_str}%',))
        categories = {r[0]: r[1] for r in self.cursor.fetchall()}

        return income, expense, balance, categories

    def get_operations(self, month_str):
        self.cursor.execute('SELECT * FROM operations WHERE day LIKE ? ORDER BY day DESC', (f'{month_str}%',))
        return self.cursor.fetchall()


class RequestHandler(BaseHTTPRequestHandler):
    ledger = Ledger()

    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path
        query = urllib.parse.parse_qs(parsed_path.query)
        month = query.get('month', ['2026-05'])[0]

        if path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()

            income, expense, balance, categories = self.ledger.get_monthly_summary(month)
            ops = self.ledger.get_operations(month)

            html_content = f"""
            <!DOCTYPE html>
            <html lang="ru">
            <head>
                <meta charset="utf-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>Мои Финансы</title>
                <style>
                    :root {{
                        --primary: #4F46E5;
                        --bg: #F3F4F6;
                        --text: #1F2937;
                        --green: #10B981;
                        --red: #EF4444;
                        --card-bg: #FFFFFF;
                    }}
                    body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: var(--bg); color: var(--text); margin: 0; padding: 20px; }}
                    .container {{ max-width: 900px; margin: 0 auto; }}
                    header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 30px; }}
                    h1 {{ margin: 0; color: var(--primary); }}

                    .summary {{ display: flex; gap: 20px; margin-bottom: 30px; }}
                    .card {{ background: var(--card-bg); padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); flex: 1; text-align: center; }}
                    .card h3 {{ margin: 0 0 10px 0; font-size: 14px; color: #6B7280; text-transform: uppercase; letter-spacing: 1px; }}
                    .card p {{ margin: 0; font-size: 24px; font-weight: bold; }}
                    .income p {{ color: var(--green); }}
                    .expense p {{ color: var(--red); }}
                    .balance p {{ color: var(--primary); }}

                    .form-container {{ background: var(--card-bg); padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 30px; }}

                    /* Новые стили для шапки формы */
                    .form-header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }}
                    .form-header h3 {{ margin: 0; }}

                    .form-grid {{ display: grid; grid-template-columns: 1fr 1fr 1fr 1fr 1.5fr; gap: 15px; align-items: end; }}
                    .input-group {{ display: flex; flex-direction: column; }}
                    .input-group label {{ font-size: 12px; color: #6B7280; margin-bottom: 5px; }}
                    input, select {{ padding: 10px; border: 1px solid #D1D5DB; border-radius: 6px; font-size: 14px; outline: none; }}
                    input:focus, select:focus {{ border-color: var(--primary); }}
                    button {{ padding: 10px 20px; background: var(--primary); color: white; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; transition: 0.2s; }}
                    button:hover {{ background: #4338CA; }}

                    .table-container {{ background: var(--card-bg); border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); overflow: hidden; }}
                    table {{ width: 100%; border-collapse: collapse; }}
                    th, td {{ padding: 15px; text-align: left; border-bottom: 1px solid #E5E7EB; }}
                    th {{ background: #F9FAFB; font-weight: 600; color: #6B7280; font-size: 14px; }}
                    tr:last-child td {{ border-bottom: none; }}
                    .text-green {{ color: var(--green); font-weight: bold; }}
                    .text-red {{ color: var(--red); font-weight: bold; }}
                    .badge {{ padding: 4px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }}
                    .badge-income {{ background: #D1FAE5; color: var(--green); }}
                    .badge-expense {{ background: #FEE2E2; color: var(--red); }}
                </style>
            </head>
            <body>
            <div class="container">
                <header>
                    <h1>Учет личных финансов</h1>
                    <div>Месяц: <b>{month}</b></div>
                </header>

                <div class="summary">
                    <div class="card income"><h3>Доходы</h3><p>{income / 100:.2f} ₽</p></div>
                    <div class="card expense"><h3>Расходы</h3><p>{expense / 100:.2f} ₽</p></div>
                    <div class="card balance"><h3>Сальдо</h3><p>{balance / 100:.2f} ₽</p></div>
                </div>

                <div class="form-container">
                    <!-- Вынесли заголовок и кнопку наверх -->
                    <div class="form-header">
                        <h3>Добавить операцию</h3>
                        <button type="submit" form="add-form">Добавить</button>
                    </div>
                    <!-- Сама форма теперь без кнопки -->
                    <form id="add-form" method="POST" action="/add" class="form-grid">
                        <input type="hidden" name="csrf_token" value="{CSRF_TOKEN}">
                        <div class="input-group"><label>Дата</label><input type="date" name="day" required value="2026-05-15"></div>
                        <div class="input-group"><label>Тип</label><select name="kind"><option value="expense">Расход</option><option value="income">Доход</option></select></div>
                        <div class="input-group"><label>Категория</label><input type="text" name="category" placeholder="Продукты" required></div>
                        <div class="input-group"><label>Сумма (₽)</label><input type="number" step="0.01" name="amount" placeholder="1000" required></div>
                        <div class="input-group"><label>Комментарий</label><input type="text" name="note" placeholder="Пятерочка"></div>
                    </form>
                </div>

                <div class="table-container">
                    <table>
                        <thead>
                            <tr><th>Дата</th><th>Тип</th><th>Категория</th><th>Сумма</th><th>Комментарий</th></tr>
                        </thead>
                        <tbody>
            """
            for op in ops:
                badge = "badge-income" if op[2] == 'income' else "badge-expense"
                type_text = "Доход" if op[2] == 'income' else "Расход"
                amount_class = "text-green" if op[2] == 'income' else "text-red"
                sign = "+" if op[2] == 'income' else "-"

                html_content += f"""
                            <tr>
                                <td>{op[1]}</td>
                                <td><span class="badge {badge}">{type_text}</span></td>
                                <td>{html.escape(op[3])}</td>
                                <td class="{amount_class}">{sign}{op[4] / 100:.2f} ₽</td>
                                <td>{html.escape(op[5] or '')}</td>
                            </tr>
                """

            html_content += """
                        </tbody>
                    </table>
                </div>
            </div>
            </body>
            </html>
            """
            self.wfile.write(html_content.encode('utf-8'))

        elif path == '/export':
            ops = self.ledger.get_operations(month)
            data = [{"id": o[0], "day": o[1], "kind": o[2], "category": o[3], "amount": o[4], "note": o[5]} for o in
                    ops]
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == '/add':
            length = int(self.headers['Content-Length'])
            post_data = urllib.parse.parse_qs(self.rfile.read(length).decode('utf-8'))

            if post_data.get('csrf_token', [''])[0] != CSRF_TOKEN:
                self.send_error(403, "Invalid CSRF token")
                return

            try:
                day = post_data['day'][0]
                kind = post_data['kind'][0]
                category = post_data['category'][0]
                amount = int(float(post_data['amount'][0]) * 100)
                note = post_data.get('note', [''])[0]

                self.ledger.add_operation(day, kind, category, amount, note)
                self.send_response(303)
                self.send_header('Location', '/')
                self.end_headers()
            except Exception as e:
                self.send_error(400, f"Bad Request: {e}")


if __name__ == '__main__':
    server = HTTPServer(('127.0.0.1', 8000), RequestHandler)
    print("Сервер запущен на http://127.0.0.1:8000")
    server.serve_forever()
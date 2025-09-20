# Delivery Profit Bot

Бот для подсчета прибыли службы доставки.  
- Слушает только определенные чаты и треды.  
- Считает прибыль по триггерам с учетом разных организаций.  
- В 23:00 спрашивает расходы у администратора и считает итоговую прибыль.  
- Работает в UTC+3.  

## Запуск

1. Установить зависимости:
   ```bash
   pip install -r requirements.txt
   ```

2. Указать токен в `main.py`:
   ```python
   application = Application.builder().token("YOUR_TELEGRAM_BOT_TOKEN").build()
   ```

3. Запустить бота:
   ```bash
   python main.py
   ```

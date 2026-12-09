# Централизованная настройка пинов и параметров RP2040-Zero

# Кнопки (подключаются на GND; используется внутренняя подтяжка PULL_UP)
PIN_BTN_START = 2          # Кнопка 1: запуск ПК по реле + включение проектора (RS / IR)
PIN_BTN_BROWSER = 3        # Кнопка 2: HID мышь + клавиатура -> браузер -> vkvideo.ru

# Реле запуска ПК
PIN_RELAY_PC = 4           # Пин реле
RELAY_ACTIVE_HIGH = True   # True = активный уровень 1; False = 0
RELAY_PULSE_MS = 400       # Длительность замыкания кнопки питания ПК (мс)

# ИК-приёмник и ИК-передатчик
PIN_IR_RX = 5              # Выход ИК-приёмника (в покое = 1)
PIN_IR_TX = 6              # ИК-передатчик (светодиод через транзисторный ключ)
IR_CARRIER_HZ = 38000      # Частота несущей (38 кГц)
IR_RECORD_TIMEOUT_MS = 5000
IR_MAX_EDGES = 250

# Модуль KCL_RS232 (UART0)
UART_ID = 0
PIN_UART_TX = 0            # Передача в модуль RS-232
PIN_UART_RX = 1            # Приём от модуля RS-232
RS232_BAUDRATE = 9600
PROJECTOR_RS232_ON = b"\rPOWR 1\r"  # Замени на команду включения своего проектора

# Общие параметры
DEBOUNCE_MS = 250
CONFIG_FILE = "config.json"
DEFAULT_PROJECTOR_MODE = "RS"  # По умолчанию RS ("RS" или "IR")
DEFAULT_TARGET_OS = "windows"  # По умолчанию windows ("windows" или "macos")
VK_VIDEO_URL = "https://vkvideo.ru"

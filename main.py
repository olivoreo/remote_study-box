import sys
import time
import json
import select
import machine
import config as cfg
import storage
import infrared

btn_start = machine.Pin(cfg.PIN_BTN_START, machine.Pin.IN, machine.Pin.PULL_UP)
btn_browser = machine.Pin(cfg.PIN_BTN_BROWSER, machine.Pin.IN, machine.Pin.PULL_UP)

# --- USB HID (составная мышь + клавиатура) ---
HID_AVAILABLE = False
hid_dev = None

try:
    import usb.device
    from usb.device.hid import HIDInterface

    COMBO_DESC = bytes([
        0x05, 0x01, 0x09, 0x02, 0xA1, 0x01, 0x85, 0x01,
        0x09, 0x01, 0xA1, 0x00, 0x05, 0x09, 0x19, 0x01,
        0x29, 0x03, 0x15, 0x00, 0x25, 0x01, 0x95, 0x03,
        0x75, 0x01, 0x81, 0x02, 0x95, 0x01, 0x75, 0x05,
        0x81, 0x03, 0x05, 0x01, 0x09, 0x30, 0x09, 0x31,
        0x15, 0x81, 0x25, 0x7F, 0x75, 0x08, 0x95, 0x02,
        0x81, 0x06, 0xC0, 0xC0,
        0x05, 0x01, 0x09, 0x06, 0xA1, 0x01, 0x85, 0x02,
        0x05, 0x07, 0x19, 0xE0, 0x29, 0xE7, 0x15, 0x00,
        0x25, 0x01, 0x75, 0x01, 0x95, 0x08, 0x81, 0x02,
        0x95, 0x01, 0x75, 0x08, 0x81, 0x03, 0x95, 0x06,
        0x75, 0x08, 0x15, 0x00, 0x25, 0x65, 0x05, 0x07,
        0x19, 0x00, 0x29, 0x65, 0x81, 0x00, 0xC0,
    ])

    class ComboHID(HIDInterface):
        def __init__(self):
            super().__init__(
                COMBO_DESC,
                set_report_buf=bytearray(8),
                protocol=0,
                interface_str="RP2040-HID",
            )

        def move_mouse(self, dx=0, dy=0):
            self.send_report(bytes([1, 0, dx & 0xFF, dy & 0xFF]))

        def press_key(self, mod=0, code=0, hold_ms=35):
            self.send_report(bytes([2, mod, 0, code, 0, 0, 0, 0]))
            time.sleep_ms(hold_ms)
            self.send_report(bytes([2, 0, 0, 0, 0, 0, 0, 0]))
            time.sleep_ms(20)

    hid_dev = ComboHID()
    usb.device.get().init(hid_dev, builtin_driver=True)
    HID_AVAILABLE = True
except Exception:
    HID_AVAILABLE = False

MOD_SHIFT, MOD_GUI = 0x02, 0x08
KEY_ENTER, KEY_SPACE, KEY_R = 0x28, 0x2C, 0x15
KEYMAP = {
    "a": (0, 0x04), "b": (0, 0x05), "c": (0, 0x06), "d": (0, 0x07),
    "e": (0, 0x08), "f": (0, 0x09), "g": (0, 0x0A), "h": (0, 0x0B),
    "i": (0, 0x0C), "j": (0, 0x0D), "k": (0, 0x0E), "l": (0, 0x0F),
    "m": (0, 0x10), "n": (0, 0x11), "o": (0, 0x12), "p": (0, 0x13),
    "q": (0, 0x14), "r": (0, 0x15), "s": (0, 0x16), "t": (0, 0x17),
    "u": (0, 0x18), "v": (0, 0x19), "w": (0, 0x1A), "x": (0, 0x1B),
    "y": (0, 0x1C), "z": (0, 0x1D),
    "1": (0, 0x1E), "2": (0, 0x1F), "3": (0, 0x20), "4": (0, 0x21),
    "5": (0, 0x22), "6": (0, 0x23), "7": (0, 0x24), "8": (0, 0x25),
    "9": (0, 0x26), "0": (0, 0x27),
    "-": (0, 0x2D), "=": (0, 0x2E), ".": (0, 0x37), "/": (0, 0x38),
    ":": (MOD_SHIFT, 0x33),
}


def type_url(url):
    for ch in url:
        entry = KEYMAP.get(ch.lower())
        if entry:
            hid_dev.press_key(entry[0], entry[1], hold_ms=20)


db = storage.load_db()
status_msg = "Готово (режим проектора: {}, ОС: {})".format(db["projector_mode"], db["target_os"])


def do_button_1():
    """Кнопка 1: запуск ПК по реле и включение проектора по выбранному режиму."""
    global status_msg
    infrared.pulse_pc_relay()
    if db["projector_mode"] == "RS":
        infrared.send_rs232_power_on()
        status_msg = "Кнопка 1: ПК запущен по реле, проектор включён по RS-232"
    else:
        if infrared.simulate_signal(db["ir_signal"]):
            status_msg = "Кнопка 1: ПК запущен по реле, отправлен ИК-сигнал проектора"
        else:
            status_msg = "Кнопка 1: ПК запущен по реле, но ИК-сигнал ещё не записан"


def do_button_2():
    """Кнопка 2: HID мышь и клавиатура -> запуск браузера -> VK Video."""
    global status_msg
    target_os = db["target_os"]
    if HID_AVAILABLE and hid_dev is not None:
        hid_dev.move_mouse(dx=10, dy=0)
        time.sleep_ms(120)
        hid_dev.move_mouse(dx=-10, dy=0)
        time.sleep_ms(150)
        if target_os == "windows":
            hid_dev.press_key(MOD_GUI, KEY_R, hold_ms=50)
            time.sleep_ms(450)
            type_url(cfg.VK_VIDEO_URL)
            hid_dev.press_key(0, KEY_ENTER, hold_ms=40)
        else:
            hid_dev.press_key(MOD_GUI, KEY_SPACE, hold_ms=50)
            time.sleep_ms(450)
            type_url(cfg.VK_VIDEO_URL)
            time.sleep_ms(150)
            hid_dev.press_key(0, KEY_ENTER, hold_ms=40)
        status_msg = "Кнопка 2 (HID, {}): открыт браузер -> {}".format(target_os, cfg.VK_VIDEO_URL)
    else:
        sys.stdout.write("EVENT:OPEN_VK\n")
        status_msg = "Кнопка 2: запрос в локальный агент на открытие {}".format(cfg.VK_VIDEO_URL)


def send_state():
    payload = {
        "projector_mode": db["projector_mode"],
        "target_os": db["target_os"],
        "ir_count": len(db["ir_signal"]),
        "hid": HID_AVAILABLE,
        "status": status_msg,
    }
    sys.stdout.write("STATE:" + json.dumps(payload) + "\n")


def handle_cmd(line):
    global status_msg
    cmd = line.strip()
    if not cmd:
        return

    if cmd == "GET_STATE":
        send_state()
    elif cmd.startswith("SET_MODE:"):
        m = cmd.split(":", 1)[1].strip().upper()
        if m in ("RS", "IR"):
            db["projector_mode"] = m
            storage.save_db(db)
            status_msg = "Режим проектора: {}".format(m)
        send_state()
    elif cmd.startswith("SET_OS:"):
        o = cmd.split(":", 1)[1].strip().lower()
        if o in ("windows", "macos"):
            db["target_os"] = o
            storage.save_db(db)
            status_msg = "Целевая ОС: {}".format(o)
        send_state()
    elif cmd == "IR_RECORD":
        sig = infrared.record_signal()
        if sig:
            db["ir_signal"] = sig
            storage.save_db(db)
            status_msg = "ИК-сигнал записан ({} интервалов)".format(len(sig))
        else:
            status_msg = "Сигнал не пойман — нажми кнопку пульта напротив приёмника"
        send_state()
    elif cmd == "IR_SIMULATE":
        if infrared.simulate_signal(db["ir_signal"]):
            status_msg = "ИК-сигнал симулирован"
        else:
            status_msg = "Сначала запиши ИК-сигнал с пульта"
        send_state()
    elif cmd == "RUN_BTN1":
        do_button_1()
        send_state()
    elif cmd == "RUN_BTN2":
        do_button_2()
        send_state()


def main():
    poller = select.poll()
    poller.register(sys.stdin, select.POLLIN)

    prev_b1, prev_b2 = 1, 1
    t_b1, t_b2 = 0, 0
    buf = ""

    while True:
        now = time.ticks_ms()

        b1 = btn_start.value()
        if prev_b1 == 1 and b1 == 0 and time.ticks_diff(now, t_b1) > cfg.DEBOUNCE_MS:
            t_b1 = now
            do_button_1()
        prev_b1 = b1

        b2 = btn_browser.value()
        if prev_b2 == 1 and b2 == 0 and time.ticks_diff(now, t_b2) > cfg.DEBOUNCE_MS:
            t_b2 = now
            do_button_2()
        prev_b2 = b2

        while poller.poll(0):
            ch = sys.stdin.read(1)
            if not ch:
                break
            if ch == "\n":
                handle_cmd(buf)
                buf = ""
            else:
                buf += ch

        time.sleep_ms(15)


if __name__ == "__main__":
    main()

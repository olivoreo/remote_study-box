import json
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import serial
import serial.tools.list_ports

HOST = "127.0.0.1"
PORT = 8080

lock = threading.Lock()
ser = None

state = {
    "projector_mode": "RS",
    "target_os": "windows",
    "ir_count": 0,
    "hid": True,
    "status": "Ожидание подключения к RP2040-Zero...",
}


def close_conn():
    global ser
    if ser is not None:
        try:
            ser.close()
        except Exception:
            pass
        ser = None


def find_port():
    ports = list(serial.tools.list_ports.comports())
    if not ports:
        return None

    # На macOS предпочитаем /dev/cu.* вместо /dev/tty.*
    cu_ports = [p for p in ports if "/dev/cu." in (p.device or "")]
    ordered = cu_ports + [p for p in ports if p not in cu_ports]

    for p in ordered:
        hwid = (p.hwid or "").lower()
        desc = (p.description or "").lower()
        dev = (p.device or "").lower()
        if "2e8a" in hwid or "rp2040" in desc or "usbmodem" in dev:
            return p.device

    return ordered[0].device


def get_conn():
    global ser
    if ser is not None:
        try:
            if not ser.is_open:
                close_conn()
        except Exception:
            close_conn()

    if ser is not None:
        return ser

    dev = find_port()
    if not dev:
        return None

    try:
        conn = serial.Serial(dev, 115200, timeout=1.2, write_timeout=1.0)
        time.sleep(0.15)
        ser = conn
        return ser
    except (serial.SerialException, OSError):
        close_conn()
        return None


def send_cmd(cmd, wait_s=1.2):
    with lock:
        for attempt in range(2):
            conn = get_conn()
            if not conn:
                state["status"] = "Плата отключена по USB (проверьте кабель и закройте Thonny)"
                return dict(state)

            try:
                conn.reset_input_buffer()
                conn.write((cmd + "\n").encode("utf-8"))
                conn.flush()

                deadline = time.time() + wait_s
                while time.time() < deadline:
                    raw = conn.readline()
                    if not raw:
                        break
                    line = raw.decode("utf-8", errors="ignore").strip()
                    if not line:
                        continue
                    if line == "EVENT:OPEN_VK":
                        webbrowser.open("https://vkvideo.ru")
                    elif line.startswith("STATE:"):
                        state.update(json.loads(line[6:]))
                        return dict(state)

                state["status"] = "Нет ответа от платы (проверьте, что запущен main.py)"
                return dict(state)

            except (serial.SerialException, OSError, UnicodeDecodeError):
                close_conn()
                if attempt == 0:
                    time.sleep(0.2)
                    continue
                state["status"] = "Связь с платой прервалась — переподключите USB и обновите страницу"
                return dict(state)
            except json.JSONDecodeError:
                state["status"] = "Некорректный ответ состояния от платы"
                return dict(state)

        return dict(state)


def render_html(st):
    mode = st.get("projector_mode", "RS")
    os_name = st.get("target_os", "windows")
    ir_count = st.get("ir_count", 0)
    hid_ok = bool(st.get("hid", False))
    msg = st.get("status", "")

    rs_active = "active" if mode == "RS" else ""
    ir_active = "active" if mode == "IR" else ""
    win_active = "active" if os_name == "windows" else ""
    mac_active = "active" if os_name == "macos" else ""
    hid_label = "HID активен" if hid_ok else "HID недоступен (fallback)"

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>Панель управления стендом (RP2040-Zero)</title>
  <style>
    body {{
      margin: 0;
      min-height: 100vh;
      display: flex;
      justify-content: center;
      align-items: center;
      background: #0f172a;
      color: #e2e8f0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      padding: 16px;
      box-sizing: border-box;
    }}
    .card {{
      width: 100%;
      max-width: 480px;
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 16px;
      padding: 22px;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: 20px;
      text-align: center;
    }}
    .meta {{
      text-align: center;
      font-size: 12px;
      color: #94a3b8;
      margin-bottom: 16px;
    }}
    .status {{
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: 10px;
      padding: 10px 12px;
      font-size: 13px;
      margin-bottom: 16px;
      text-align: center;
      color: #f8fafc;
    }}
    .section {{
      margin-bottom: 14px;
    }}
    .label {{
      font-size: 12px;
      color: #94a3b8;
      margin-bottom: 6px;
    }}
    .row {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }}
    a.btn {{
      flex: 1;
      min-width: 110px;
      text-align: center;
      text-decoration: none;
      padding: 10px 12px;
      border-radius: 10px;
      font-size: 14px;
      font-weight: 600;
      background: #334155;
      color: #f8fafc;
    }}
    a.btn.active {{
      background: #2563eb;
      color: #fff;
    }}
    a.btn.go {{
      background: #16a34a;
      color: #fff;
    }}
    a.btn.warn {{
      background: #d97706;
      color: #fff;
    }}
    a.btn.sub {{
      background: #475569;
      color: #fff;
    }}
  </style>
</head>
<body>
  <div class="card">
    <h1>Стенд управления ПК и проектором</h1>
    <div class="meta">RP2040-Zero · {hid_label} · ИК-интервалов: {ir_count}</div>
    <div class="status">{msg}</div>

    <div class="section">
      <div class="label">Основные сценарии</div>
      <div class="row">
        <a class="btn go" href="/run/btn1">Кнопка 1 (ПК + проектор)</a>
        <a class="btn go" href="/run/btn2">Кнопка 2 (VK Video)</a>
      </div>
    </div>

    <div class="section">
      <div class="label">Режим проектора</div>
      <div class="row">
        <a class="btn {rs_active}" href="/mode/RS">RS-232</a>
        <a class="btn {ir_active}" href="/mode/IR">ИК (IR)</a>
      </div>
    </div>

    <div class="section">
      <div class="label">Целевая ОС для макроса</div>
      <div class="row">
        <a class="btn {win_active}" href="/os/windows">Windows</a>
        <a class="btn {mac_active}" href="/os/macos">macOS</a>
      </div>
    </div>

    <div class="section">
      <div class="label">ИК-пульт и обновление</div>
      <div class="row">
        <a class="btn warn" href="/ir/record">Записать ИК</a>
        <a class="btn warn" href="/ir/sim">Тест ИК</a>
        <a class="btn sub" href="/">Обновить</a>
      </div>
    </div>
  </div>
</body>
</html>"""


class PanelHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/run/btn1":
            st = send_cmd("RUN_BTN1", wait_s=2.5)
        elif path == "/run/btn2":
            st = send_cmd("RUN_BTN2", wait_s=2.5)
        elif path.startswith("/mode/"):
            mode = path.split("/", 2)[2].upper()
            st = send_cmd(f"SET_MODE:{mode}")
        elif path.startswith("/os/"):
            os_name = path.split("/", 2)[2].lower()
            st = send_cmd(f"SET_OS:{os_name}")
        elif path == "/ir/record":
            st = send_cmd("IR_RECORD", wait_s=5.0)
        elif path == "/ir/sim":
            st = send_cmd("IR_SIMULATE", wait_s=2.0)
        elif path == "/cmd" and "c" in qs:
            st = send_cmd(qs["c"][0], wait_s=2.0)
        else:
            st = send_cmd("GET_STATE", wait_s=1.2)

        body = render_html(st).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    server = ThreadingHTTPServer((HOST, PORT), PanelHandler)
    print(f"Веб-панель запущена: http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        close_conn()
        server.server_close()


if __name__ == "__main__":
    main()

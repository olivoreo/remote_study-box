import time
import machine
import config as cfg

relay_pc = machine.Pin(cfg.PIN_RELAY_PC, machine.Pin.OUT)
relay_pc.value(0 if cfg.RELAY_ACTIVE_HIGH else 1)

ir_rx = machine.Pin(cfg.PIN_IR_RX, machine.Pin.IN, machine.Pin.PULL_UP)
ir_tx = machine.Pin(cfg.PIN_IR_TX, machine.Pin.OUT)
ir_tx.value(0)

uart = machine.UART(
    cfg.UART_ID,
    baudrate=cfg.RS232_BAUDRATE,
    tx=machine.Pin(cfg.PIN_UART_TX),
    rx=machine.Pin(cfg.PIN_UART_RX),
)


def pulse_pc_relay():
    on_v = 1 if cfg.RELAY_ACTIVE_HIGH else 0
    off_v = 0 if cfg.RELAY_ACTIVE_HIGH else 1
    relay_pc.value(on_v)
    time.sleep_ms(cfg.RELAY_PULSE_MS)
    relay_pc.value(off_v)


def send_rs232_power_on():
    uart.write(cfg.PROJECTOR_RS232_ON)


def record_signal(timeout_ms=cfg.IR_RECORD_TIMEOUT_MS, max_edges=cfg.IR_MAX_EDGES):
    """Записывает сырые длительности импульсов и пауз (мкс) с ИК-приёмника."""
    timings = []
    t0 = time.ticks_ms()

    while ir_rx.value() == 1:
        if time.ticks_diff(time.ticks_ms(), t0) > timeout_ms:
            return []
        time.sleep_us(20)

    cur = ir_rx.value()
    last_t = time.ticks_us()

    while len(timings) < max_edges:
        val = ir_rx.value()
        now_t = time.ticks_us()
        if val != cur:
            dt = time.ticks_diff(now_t, last_t)
            if dt > 0:
                timings.append(dt)
            cur = val
            last_t = now_t
        if time.ticks_diff(now_t, last_t) > 45000 and len(timings) > 4:
            break

    return timings


def _burst_carrier(duration_us):
    if duration_us <= 0:
        return
    half_us = max(1, int(1_000_000 // (2 * cfg.IR_CARRIER_HZ)))
    end_t = time.ticks_add(time.ticks_us(), duration_us)
    while time.ticks_diff(end_t, time.ticks_us()) > 0:
        ir_tx.value(1)
        time.sleep_us(half_us)
        ir_tx.value(0)
        time.sleep_us(half_us)


def simulate_signal(timings):
    """Воспроизводит записанный сигнал пульта через ИК-передатчик."""
    if not timings:
        return False
    is_mark = True
    for dt in timings:
        if is_mark:
            _burst_carrier(dt)
        else:
            ir_tx.value(0)
            time.sleep_us(dt)
        is_mark = not is_mark
    ir_tx.value(0)
    return True

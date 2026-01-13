import json
import sys
import time
import datetime
import requests
import signal
from pathlib import Path

CONFIG_PATH = Path(Path(__file__).parent / "maksym_rosokha_config.json")
shutdown_requested = False

# Pobiera dane z json pliku oraz robi obsługę błędów
def parse_json(path):
    data = None
    interval = None
    timeout = None
    urls = None
    log_history = None

    try:
        with open(path, "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        print("File not found")
        sys.exit(1)
    try:
        interval = data['days'][get_week_day()]['interval']
        timeout = data['timeout']
        urls = data['days'][get_week_day()]['urls']
        if not urls:
            print("There are no urls for today")
            sys.exit(0)
        log_history = data['log_history']
    except KeyError:
        print("Key not found")
        sys.exit(1)

    check_type(interval, float, "interval")
    check_type(timeout, float, "timeout")
    check_type(urls, list, "urls")

    return (float(interval), float(timeout), list(urls), log_history)

# Sprawdza czy zmienna jest poprawnego typu
def check_type(var, expected_type, name):
    try:
        expected_type(var)
    except ValueError:
        print(f"Incorrect type '{type(var).__name__}' for {name}")
        print(f"The type must be '{expected_type.__name__}'")
        sys.exit(1)

# Sprawdza w określonym interwale dostępność wszystkich stron z listy
# wraz z pomiarem czasu odpowiedzi
def ping_urls(interval, timeout, urls, log_history):
    global shutdown_requested
    current_day = get_week_day()
    while not shutdown_requested:
        if not current_day == get_week_day():
            interval, timeout, urls, log_history = parse_json(CONFIG_PATH)
            current_day = get_week_day()

        log = '\n' + str(datetime.datetime.now()) + '\n'
        for url in urls:
            if shutdown_requested:
                break
            start = time.perf_counter()

            try:
                response = requests.get(url, timeout=timeout)
                execution_time = time.perf_counter() - start

                log += f"[OK] {url}\n"
                log += f"Status HTTP: {response.status_code}\n"
                log += f"Response time: {execution_time:.3f}s\n"
            except requests.exceptions.Timeout:
                log += f"[TIMEOUT] {url}\n"
                log += f"No response in {timeout}s\n"
            except requests.exceptions.RequestException as e:
                log += f"[ERROR] {url}\n"
                log += f"Message: {e}\n"
            except Exception as e:
                log += f"[Error] {e}\n"

            print(log)
            save_log(log, log_history)
            log = str()

        for _ in range(int(interval * 10)):
            if shutdown_requested:
                break
            time.sleep(0.1)


# Zapisuje wartość zmiennej log do pliku log_history
def save_log(log, log_history):
    try:
        with open(log_history, "a") as f:
            f.write(log)
    except FileNotFoundError:
        print("File for saving logs not found")
    except Exception as e:
        print(f"ERROR: {e}")


# Handler sygnału
def handle_sigint(signum, frame):
    global shutdown_requested
    print("\n* * * Graceful shutdown requested * * *\n")
    shutdown_requested = True

# Zwraca dzień tygodnia w formie pisemnej
def get_week_day():
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    week_day_number = datetime.datetime.now().weekday()
    return day_names[week_day_number]

# Start programu
if __name__ == "__main__":
    # rejestracja handlera
    signal.signal(signal.SIGINT, handle_sigint)
    interval, timeout, urls, log_history = parse_json(CONFIG_PATH)
    ping_urls(interval, timeout, urls, log_history)

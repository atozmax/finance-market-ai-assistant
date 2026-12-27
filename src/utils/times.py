from datetime import datetime

def get_now_timestamp_string() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

if __name__ == "__main__":
    print(get_now_timestamp_string())
def is_valid_port(n):
    return 1 <= n <= 65535


if __name__ == "__main__":
    print(is_valid_port(443))

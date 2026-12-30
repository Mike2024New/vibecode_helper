def calculate_total(price: int, count: int, discount: int = 0) -> int:
    total = max(0, price * count - discount)
    return total


def main():
    x = 5
    print(f"Старт цикла до {x}:")
    for i in range(x):
        print(f"Шаг {i}: {calculate_total(10, i, 5)}")


if __name__ == "__main__":
    main()
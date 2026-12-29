"""Sao kê tài khoản BIDV theo ngày: sổ giao dịch luôn xếp theo ngày; tra khoảng ngày bằng bisect; đo so với cách duyệt cả sổ."""
from bisect import bisect_left, bisect_right
from datetime import date
import random
import time


def make_rows():
    """Có sẵn. Dữ liệu mẫu: list (ngày, mã, số tiền, nội dung) xếp theo ngày; cùng ngày theo thứ tự phát sinh."""
    return [("2026-12-01", "GD0001", 15000000, "Nhận lương"), ("2026-12-01", "GD0002", -350000, "Thanh toán điện"),
            ("2026-12-03", "GD0003", -1200000, "Chuyển khoản"), ("2026-12-05", "GD0004", -89000, "Mua sắm online"),
            ("2026-12-05", "GD0005", 2000000, "Nhận chuyển khoản"), ("2026-12-05", "GD0006", -45000, "Cà phê"),
            ("2026-12-08", "GD0007", -5000000, "Gửi tiết kiệm"), ("2026-12-10", "GD0008", -150000, "Nạp điện thoại")]


def money(value):
    """Có sẵn. -350000 -> "-350.000đ"."""
    return "{:,}".format(value).replace(",", ".") + "đ"


def check_date(text):
    """Có sẵn. Ngày dạng YYYY-MM-DD; trả chuỗi đã bỏ khoảng trắng."""
    t = text.strip()
    p = t.split("-")
    if len(t) != 10 or len(p) != 3 or not all(x.isdigit() for x in p) or len(p[0]) != 4:
        raise ValueError("Ngày phải có dạng YYYY-MM-DD")
    try:
        date(int(p[0]), int(p[1]), int(p[2]))
    except ValueError:
        raise ValueError("Ngày phải có dạng YYYY-MM-DD")
    return t


def period_scan(rows, start, end):
    """Có sẵn. Bản cũ: duyệt cả sổ, trả các giao dịch có start <= ngày <= end."""
    return [r for r in rows if start <= r[0] <= end]


class Statement:
    """Sổ giao dịch luôn xếp theo ngày; dates là list ngày song song với rows (dates[i] == rows[i][0])."""

    def __init__(self, rows=()):
        self.rows = list(rows)
        self.dates = [r[0] for r in self.rows]
        self.next_no = len(self.rows) + 1

    def add(self, date_text, amount_text, note):
        """Thêm giao dịch; cùng ngày thì đứng sau các giao dịch đã có của ngày đó. Trả (mã mới, vị trí đã chèn)."""
        date_value = check_date(date_text)
        raw_amount = str(amount_text).strip()
        try:
            if not raw_amount or not raw_amount.lstrip("+-").isdigit():
                raise ValueError
            amount = int(raw_amount)
            if amount == 0 or not -500000000 <= amount <= 500000000:
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError("Số tiền phải là số nguyên khác 0, từ -500000000 đến 500000000")

        content = str(note).strip()
        if not 1 <= len(content) <= 30:
            raise ValueError("Nội dung phải có từ 1 đến 30 ký tự")

        index = bisect_right(self.dates, date_value)
        code = "GD%04d" % self.next_no
        self.rows.insert(index, (date_value, code, amount, content))
        self.dates.insert(index, date_value)
        self.next_no += 1
        return code, index

    def bounds(self, start_text, end_text):
        """Trả (vị trí đầu, vị trí sau cuối) của khoảng ngày [start, end], dùng bisect, không vòng lặp."""
        start = check_date(start_text)
        end = check_date(end_text)
        if start > end:
            raise ValueError("Khoảng ngày không hợp lệ: %s - %s" % (start, end))
        return bisect_left(self.dates, start), bisect_right(self.dates, end)

    def period(self, start_text, end_text):
        """Các giao dịch trong khoảng ngày (list mới)."""
        first, after_last = self.bounds(start_text, end_text)
        return self.rows[first:after_last]

    def summary(self, start_text, end_text):
        """Trả (số giao dịch, tổng tiền vào, tổng tiền ra) trong khoảng ngày; tiền ra là số âm."""
        transactions = self.period(start_text, end_text)
        incoming = sum(row[2] for row in transactions if row[2] > 0)
        outgoing = sum(row[2] for row in transactions if row[2] < 0)
        return len(transactions), incoming, outgoing


def fake_rows(rng, count):
    """Có sẵn. Sổ giả: count giao dịch trong năm 2026, xếp theo ngày."""
    days = sorted("2026-%02d-%02d" % (rng.randint(1, 12), rng.randint(1, 28)) for _ in range(count))
    return [(d, "GD%06d" % k, rng.choice((-1, 1)) * rng.randint(1, 500) * 1000, "x") for k, d in enumerate(days)]


def benchmark(sizes=(20000, 40000, 80000), queries=200):
    """Mỗi n một dòng (n, ms duyệt cả sổ, ms bisect) cho cùng queries khoảng ngày ngẫu nhiên; hạt giống 20."""
    rng = random.Random(20)
    results = []
    for size in sizes:
        rows = fake_rows(rng, size)
        statement = Statement(rows)
        ranges = []
        for _ in range(queries):
            a = "2026-%02d-%02d" % (rng.randint(1, 12), rng.randint(1, 28))
            b = "2026-%02d-%02d" % (rng.randint(1, 12), rng.randint(1, 28))
            ranges.append((min(a, b), max(a, b)))

        started = time.perf_counter()
        for start, end in ranges:
            period_scan(rows, start, end)
        scan_ms = (time.perf_counter() - started) * 1000

        started = time.perf_counter()
        for start, end in ranges:
            first, last = statement.bounds(start, end)
            statement.rows[first:last]
        bisect_ms = (time.perf_counter() - started) * 1000
        results.append((size, scan_ms, bisect_ms))
    return results

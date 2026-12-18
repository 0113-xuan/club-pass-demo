import uuid
from dataclasses import dataclass

# 自訂錯誤類型（防弊攔截）
class InvalidCapacityError(ValueError):
    pass

class InvalidInputError(ValueError):
    pass

class DuplicateRegistrationError(ValueError):
    pass

class CapacityFullError(ValueError):
    pass

class UnpaidCheckInError(ValueError):
    pass

class DuplicateCheckInError(ValueError):
    pass

class InvalidTokenError(ValueError):
    pass


def calculate_ticket_fee(base_price: int, is_member: bool, is_early_bird: bool) -> int:
    """計算票價：社員 8 折、早鳥折 50 元，最低保底 0 元"""
    price = base_price * 0.8 if is_member else base_price
    if is_early_bird:
        price -= 50
    return max(0, int(price))


@dataclass
class Registration:
    event_name: str
    student_id: str
    email: str
    fee: int
    token: str
    is_paid: bool = False
    is_checked_in: bool = False


class ClubSystemService:
    def __init__(self, max_capacity: int = 50, base_price: int = 200):
        # 邊界檢查：人數上限必須在 1 ~ 500 之間
        if not (1 <= max_capacity <= 500):
            raise InvalidCapacityError(f"活動上限 {max_capacity} 超出合理範圍 (1~500)")
        self.max_capacity = max_capacity
        self.base_price = base_price
        self.registrations_by_student: dict[str, Registration] = {}
        self.registrations_by_token: dict[str, Registration] = {}

    def register_student(
        self,
        event_name: str,
        student_id: str,
        email: str,
        is_member: bool = False,
        is_early_bird: bool = False,
    ) -> Registration:
        # 格式檢查
        if not student_id or len(student_id) < 5 or "@" not in email:
            raise InvalidInputError("學號或 Email 格式不正確")
        # 重複報名檢查
        if student_id in self.registrations_by_student:
            raise DuplicateRegistrationError(f"學號 {student_id} 已報名過")
        # 名額額滿防超收
        if len(self.registrations_by_student) >= self.max_capacity:
            raise CapacityFullError("活動名額已額滿")

        fee = calculate_ticket_fee(self.base_price, is_member, is_early_bird)
        token = f"CLUB-{event_name}-{student_id}-{uuid.uuid4().hex[:8]}"
        reg = Registration(event_name, student_id, email, fee, token)

        self.registrations_by_student[student_id] = reg
        self.registrations_by_token[token] = reg
        return reg

    def confirm_payment(self, token: str) -> None:
        if token not in self.registrations_by_token:
            raise InvalidTokenError("無效的 QR Code 憑證")
        self.registrations_by_token[token].is_paid = True

    def check_in(self, token: str) -> Registration:
        if token not in self.registrations_by_token:
            raise InvalidTokenError("偽造或不存在的 QR Code")
        reg = self.registrations_by_token[token]
        if not reg.is_paid:
            raise UnpaidCheckInError("未繳費，攔截入場")
        if reg.is_checked_in:
            raise DuplicateCheckInError("重複刷碼，攔截重複入場")
        reg.is_checked_in = True
        return reg
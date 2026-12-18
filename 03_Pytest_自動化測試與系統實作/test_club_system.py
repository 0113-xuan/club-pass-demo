import pytest
from club_system import (
    ClubSystemService,
    calculate_ticket_fee,
    InvalidCapacityError,
    InvalidInputError,
    DuplicateRegistrationError,
    CapacityFullError,
    UnpaidCheckInError,
    DuplicateCheckInError,
    InvalidTokenError,
)


class TestUnitTicketFeeAndBoundary:
    def test_capacity_default_and_valid_boundaries(self):
        svc1 = ClubSystemService(max_capacity=1)
        svc2 = ClubSystemService(max_capacity=500)
        assert svc1.max_capacity == 1
        assert svc2.max_capacity == 500

    @pytest.mark.parametrize("bad_capacity", [0, -1, 501])
    def test_capacity_out_of_range_blocked(self, bad_capacity):
        with pytest.raises(InvalidCapacityError):
            ClubSystemService(max_capacity=bad_capacity)

    def test_fee_regular_non_member(self):
        assert calculate_ticket_fee(200, False, False) == 200

    def test_fee_member_discount_80_percent(self):
        assert calculate_ticket_fee(200, True, False) == 160

    def test_fee_early_bird_minus_50(self):
        assert calculate_ticket_fee(200, False, True) == 150

    def test_fee_member_plus_early_bird_stacked(self):
        assert calculate_ticket_fee(200, True, True) == 110

    def test_fee_floor_at_zero_never_negative(self):
        assert calculate_ticket_fee(30, True, True) == 0

    def test_invalid_student_id_or_email_blocked(self):
        svc = ClubSystemService()
        with pytest.raises(InvalidInputError):
            svc.register_student("DANCE", "", "bad-email")

    def test_duplicate_student_registration_blocked(self):
        svc = ClubSystemService()
        svc.register_student("DANCE", "S1120308", "a@school.edu")
        with pytest.raises(DuplicateRegistrationError):
            svc.register_student("DANCE", "S1120308", "a@school.edu")

    def test_exact_capacity_limit_blocks_overflow(self):
        svc = ClubSystemService(max_capacity=2)
        svc.register_student("DANCE", "S1120001", "1@school.edu")
        svc.register_student("DANCE", "S1120002", "2@school.edu")
        with pytest.raises(CapacityFullError):
            svc.register_student("DANCE", "S1120003", "3@school.edu")


class TestIntegrationRegistrationToCheckIn:
    def test_end_to_end_register_pay_qrcode_and_checkin(self):
        svc = ClubSystemService(max_capacity=50, base_price=200)
        reg = svc.register_student(
            "DANCE", "S1120308", "chen@school.edu", is_member=True, is_early_bird=True
        )
        assert reg.fee == 110
        svc.confirm_payment(reg.token)
        checked = svc.check_in(reg.token)
        assert checked.is_checked_in is True

    def test_unpaid_ticket_blocked_until_payment_confirmed(self):
        svc = ClubSystemService()
        reg = svc.register_student("DANCE", "S1120308", "chen@school.edu")
        with pytest.raises(UnpaidCheckInError):
            svc.check_in(reg.token)

    def test_duplicate_or_forged_qrcode_rejected_at_gate(self):
        svc = ClubSystemService()
        reg = svc.register_student("DANCE", "S1120308", "chen@school.edu")
        svc.confirm_payment(reg.token)
        svc.check_in(reg.token)
        with pytest.raises(DuplicateCheckInError):
            svc.check_in(reg.token)
        with pytest.raises(InvalidTokenError):
            svc.check_in("FAKE-TOKEN-999")
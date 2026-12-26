"""Quy ước đếm hộp dùng chung cho đánh giá video và benchmark."""

OBSERVATION_PROTOCOL = "observed_only_v1"


def is_observation(obj: dict) -> bool:
    """Hộp duy trì hiển thị khi mất dấu không có quan sát mới."""
    return not obj.get("is_coasted", False)

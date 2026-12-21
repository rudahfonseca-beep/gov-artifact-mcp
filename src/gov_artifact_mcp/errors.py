OPAQUE_NOT_FOUND = "ARTIFACT_OR_DEAL_NOT_FOUND"


class GovError(Exception):
    def __init__(self, public_message: str, reason_code: str, deal_id: str | None = None):
        super().__init__(public_message)
        self.public_message = public_message
        self.reason_code = reason_code
        self.deal_id = deal_id


def not_found(deal_id: str | None = None) -> GovError:
    return GovError(OPAQUE_NOT_FOUND, "NOT_FOUND", deal_id)

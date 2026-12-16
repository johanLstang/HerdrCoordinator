"""An idle slot has a stable worker ID, but no task identity."""

from typing import Annotated
from uuid import UUID

from pydantic import Field, model_validator

from orchestrator.domain.worker_contracts import Contract


class Slot(Contract):
    number: Annotated[int, Field(ge=1, le=3)]
    worker: UUID
    session: UUID
    revision: Annotated[int, Field(ge=0)]
    task: UUID | None
    run: UUID | None

    @model_validator(mode="after")
    def consistent(self):
        if (self.task is None) != (self.run is None) or self.run and self.revision == 0:
            raise ValueError("partial assignment")
        return self
